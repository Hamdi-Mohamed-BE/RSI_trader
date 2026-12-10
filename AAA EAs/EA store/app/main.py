from __future__ import annotations

import json
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError as PydanticValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .catalog import (
    FILTERED_AUDIT_ROOT,
    INSTALLER_PATH,
    NEWS_PULSE_BTC_3Y_ROOT,
    NEWS_PULSE_CALENDAR_ROOT,
    PACKAGE_ROOT,
    SELECTED_PORTFOLIO_ROOT,
    STORE_ROOT,
    WHATSAPP_NUMBER,
    Product,
    get_development_catalog,
    get_catalog,
    get_website_product as get_product,
    get_website_catalog,
    get_sellable_catalog,
    _legacy_news_pulse_hard_evidence,
    package_buy_url,
)
from .ea_review import PHASE_LABELS, review_data, phase_links
from .portfolios import STATUSES as PORTFOLIO_STATUSES, PERIODS as PORTFOLIO_PERIODS, portfolio_catalog, portfolio_by_slug, portfolio_history, portfolio_scenario
from .evidence_cache import (
    DEFAULT_PERIOD,
    PERIOD_OPTIONS,
    cache_manifest,
    load_cached_trade,
    load_portfolio_cache,
    load_portfolio_summary,
    load_product_cache,
    load_product_summary,
    validate_period,
)
from .evidence_series import parse_mt5_balance_series
from .mt5_live import live_mt5
from .mt5_evidence_jobs import _native_trades, mt5_evidence_jobs
from .trade_metrics import enrich_trades, outcome_streaks
from .news_evidence import load_news_summary
from .risk_metrics import SHARPE_DEFINITION, SHARPE_LABEL, portfolio_sharpe, product_sharpe
from .risk_visuals import risk_series, sharpe_sparkline_svg, streak_bars_svg
from .prop_sim.service import SimRequest, catalog_payload, run_simulation
from .prop_sim.ratelimit import SlidingWindowLimiter
from .strategy_health import load_board as load_health_board, load_detail as load_health_detail
from .store import integration as store_integration
from .store.config import store_enabled
from .store.pricing import package_sale_cents, sale_cents


@asynccontextmanager
async def lifespan(_app: FastAPI):
    live_mt5.start()
    store_integration.startup()
    try:
        yield
    finally:
        store_integration.shutdown()
        live_mt5.stop()


app = FastAPI(
    title="Calyx",
    description="Evidence-first MT5 Expert Advisor catalogue synchronized with the active installer.",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STORE_ROOT / "static"), name="static")
templates = Jinja2Templates(directory=STORE_ROOT / "templates")


def money(value: float | int) -> str:
    return f"${value:,.0f}" if float(value).is_integer() else f"${value:,.2f}"


def percent(value: float | int, signed: bool = False) -> str:
    prefix = "+" if signed and float(value) > 0 else ""
    return f"{prefix}{float(value):,.2f}%"


templates.env.filters["money"] = money
templates.env.filters["percent"] = percent


def card_risk_visuals(product: Product, period: str = DEFAULT_PERIOD) -> dict[str, str]:
    """Inline Sharpe-trend sparkline and streak bars for a catalogue card (cached per trade-file mtime)."""
    try:
        mode = "standard" if product.label.startswith("News Pulse ") else _recommended_mode(product)
        summary = load_product_summary(product.slug, mode, period)
        data = risk_series(product.slug, mode, period, (summary or {}).get("stats"))
    except (ValueError, OSError):
        data = None
    if not data:
        return {"sparkline": "", "streaks": ""}
    return {"sparkline": sharpe_sparkline_svg(data["rolling_sharpe"]), "streaks": streak_bars_svg(data["streaks"])}


templates.env.globals["card_risk_visuals"] = card_risk_visuals


def _recommended_mode(product: Product) -> str:
    if product.recommended_dynamic_mode and product.dynamic_mode_supported:
        return "dynamic"
    if product.recommended_safe_mode and product.safe_filter_supported:
        return "safe"
    return "standard"


def _cached_display_product(product: Product, period: str = DEFAULT_PERIOD) -> Product:
    mode = _recommended_mode(product)
    base_evidence = product.dynamic_evidence if mode == "dynamic" else product.safe_evidence if mode == "safe" else product.evidence
    cached = load_news_summary(product.slug, period) if product.label.startswith("News Pulse ") else load_product_summary(product.slug, mode, period)
    if not cached or not cached.get("stats") or base_evidence is None:
        return product
    stats = cached["stats"]
    sharpe_mode = "standard" if product.label.startswith("News Pulse ") else mode
    evidence = base_evidence.model_copy(
        update={
            "sharpe_annualized": product_sharpe(product.slug, sharpe_mode, period, stats),
            "label": cached.get("evidence_label") or f"Precomputed {next(option['label'] for option in PERIOD_OPTIONS if option['value'] == period)} — active recommended configuration",
            "period": str(cached["period"]),
            "return_pct": float(stats.get("return_pct") or 0),
            "profit_factor": float(stats.get("profit_factor") or 0),
            "win_rate_pct": float(stats.get("win_rate_pct") or 0),
            "drawdown_pct": float(stats.get("max_drawdown_pct") or 0),
            "trades": int(stats.get("trades") or 0),
            "sharpe_ratio": stats.get("sharpe_ratio"),
            "recovery_factor": stats.get("recovery_factor"),
            "max_win_streak": stats.get("max_win_streak"),
            "max_loss_streak": stats.get("max_loss_streak"),
            "history_quality": str(cached.get("history_quality") or "Native MT5 report"),
            "source_note": str(cached.get("notice")),
            "status": cached.get("evidence_status", base_evidence.status),
        }
    )
    changes: dict[str, Any] = {"evidence": evidence}
    if period == "1y":
        changes.update({"one_year_evidence": evidence, "one_year_return_pct": evidence.return_pct})
    return product.model_copy(update=changes)


def _display_catalog(period: str = DEFAULT_PERIOD) -> list[Product]:
    return [_cached_display_product(product, period) for product in get_website_catalog()
            if period in product.supported_evidence_periods]


@lru_cache(maxsize=4)
def _verified_news_payload(slug: str) -> dict[str, Any] | None:
    """Retain old trade identities for bookmarked legacy chart endpoints only.

    Current cards/details use independently tested, period-matched caches.
    """
    product = get_product(slug)
    if product is None or product.evidence is None or not product.label.startswith("News Pulse "):
        return None

    if product.label == "News Pulse BTC":
        path = NEWS_PULSE_BTC_3Y_ROOT / "OFFICIAL 3Y RESULTS.json"
        if not path.is_file():
            return None
        row = json.loads(path.read_text(encoding="utf-8-sig"))
        report = NEWS_PULSE_BTC_3Y_ROOT / "Backtest Reports" / "btcusd__official-3y.htm"
        initial_balance = float(row["initial_balance"])
    elif product.label in {"News Pulse XAU", "News Pulse XAG"}:
        asset = "xauusd" if product.label == "News Pulse XAU" else "xagusd"
        path = NEWS_PULSE_CALENDAR_ROOT / "schedule-replay-results.json"
        if not path.is_file():
            return None
        audit = json.loads(path.read_text(encoding="utf-8-sig"))
        row = next((item for item in audit.get("results", []) if item.get("asset") == asset), None)
        if row is None:
            return None
        replay = row["fxmacrodata_schedule"]
        report = NEWS_PULSE_CALENDAR_ROOT / "Schedule Replay Reports" / f"{asset}--fxmacrodata_schedule.htm"
        initial_balance = float(replay["metrics"]["initial_balance"])
    else:
        # EURUSD has no matching legacy chart identity; never return XAG history.
        return None

    if not report.is_file():
        return None
    # Retain the archived chart endpoint for old browser tabs; its trade IDs
    # must keep referring to the old replay, not the newly published periods.
    evidence = _legacy_news_pulse_hard_evidence(product.label)
    if evidence is None:
        return None
    start, end = evidence.period.split(" to ", 1)
    trades = enrich_trades(_native_trades(report, product.label), slug, starting_balance=initial_balance)
    for trade in trades:
        # Verified News Pulse evidence is rebuilt directly from the corrected
        # schedule report, so it is not addressable through the fixed-period
        # cache or a temporary MT5 job.  Give the browser an explicit stable
        # identifier for the verified-trade chart endpoint.
        trade["verified_news_slug"] = slug
    streaks = outcome_streaks(trades)
    commission = round(sum(float(trade.get("commission") or 0) for trade in trades), 2)
    swap = round(sum(float(trade.get("swap") or 0) for trade in trades), 2)
    net_profit = initial_balance * evidence.return_pct / 100.0
    stats = {
        "initial_balance": round(initial_balance, 2),
        "final_balance": round(initial_balance + net_profit, 2),
        "net_profit": round(net_profit, 2),
        "return_pct": evidence.return_pct,
        "profit_factor": evidence.profit_factor,
        "win_rate_pct": evidence.win_rate_pct,
        "max_drawdown_pct": evidence.drawdown_pct,
        "trades": evidence.trades,
        "sharpe_ratio": evidence.sharpe_ratio,
        "recovery_factor": evidence.recovery_factor,
        "history_quality": evidence.history_quality,
        "max_win_streak": streaks["max_win_streak"],
        "max_loss_streak": streaks["max_loss_streak"],
        "commission": commission,
        "swap": swap,
        "total_costs": round(commission + swap, 2),
        "from": start,
        "to": end,
    }
    return {
        "label": product.label,
        "period": evidence.period,
        "period_key": "verified",
        "mode": "standard",
        "currency": "USD",
        "series": list(parse_mt5_balance_series(report)),
        "stats": stats,
        "trades": trades,
        "available_from": start,
        "available_to": end,
        "cached_trade_count": len(trades),
        "displayed_trade_count": len(trades),
        "trade_coverage_from": trades[0]["open_time"] if trades else None,
        "trade_coverage_to": trades[-1]["close_time"] if trades else None,
        "notice": evidence.source_note,
        "source": "verified-news-schedule-replay",
        "generated_at": datetime.fromtimestamp(report.stat().st_mtime, timezone.utc).isoformat(),
        "history_quality": evidence.history_quality,
    }


def _base_context(request: Request, active: str) -> dict[str, Any]:
    products = get_sellable_catalog()
    development = get_development_catalog()
    return {
        "request": request,
        "active": active,
        "product_count": len(get_website_catalog()),
        "installer_product_count": len(get_catalog()),
        "development_count": len(development),
        "whatsapp_number": WHATSAPP_NUMBER,
        "whatsapp_display": "+216 93 830 957",
        "current_year": datetime.now().year,
        "sharpe_label": SHARPE_LABEL,
        "sharpe_definition": SHARPE_DEFINITION,
        "installer_updated": datetime.fromtimestamp(INSTALLER_PATH.stat().st_mtime).strftime("%d %b %Y"),
        "review_by_slug": review_data()['by_slug'],
        "review_counts": review_data()['counts'],
        "review_total": review_data()['total'],
        "review_phase_labels": PHASE_LABELS,
        "review_phase_links": phase_links(request),
    }


def _portfolio_audit(mode: str = "standard", period: str = DEFAULT_PERIOD) -> dict[str, Any]:
    cached = load_portfolio_summary(mode, period) if mode in {"standard", "current"} else None
    if cached and cached.get("stats"):
        combined = cached["stats"]
        return {
            "available": True,
            "tested_eas": int(cached.get("tested_ea_count", cached.get("included_ea_count", 0))),
            "initial": float(combined["initial_balance"]),
            "final": float(combined["final_balance"]),
            "net": float(combined["net_profit"]),
            "return_pct": float(combined["return_pct"]),
            "profit_factor": float(combined["profit_factor"] or 0),
            "win_rate_pct": float(combined["win_rate_pct"] or 0),
            "trades": int(combined["trades"]),
            "realized_balance_dd_pct": float(combined["max_drawdown_pct"]),
            "sharpe_ratio": portfolio_sharpe(mode, period, combined),  # site-wide annualised daily Sharpe
            "recovery_factor": float(combined.get("recovery_factor") or 0),
            "commission": float(combined.get("commission") or 0),
            "swap": float(combined.get("swap") or 0),
            "total_costs": float(combined.get("total_costs") or 0),
            "verdict": "ARCHIVED PRE-ADX/DI PORTFOLIO" if cached.get('is_current_configuration') is False else "PRECOMPUTED RECOMMENDED ADAPTIVE PORTFOLIO" if mode == "standard" else "PRECOMPUTED CURRENT PORTFOLIO",
            "period": str(cached["period"]),
            "mode": mode,
            "label": "Archived pre-ADX/DI configuration" if cached.get('is_current_configuration') is False else "Recommended adaptive configuration" if mode == "standard" else "Current configuration",
            "is_current_configuration": cached.get('is_current_configuration',True),
            "individually_filtered_eas": sum(1 for product in get_sellable_catalog() if product.exit_mode == "Dynamic 50/20"),
            "safe_by_design_eas": sum(1 for product in get_sellable_catalog() if product.recommended_safe_mode),
            "dynamic_by_design_eas": sum(1 for product in get_sellable_catalog() if product.recommended_dynamic_mode),
            "vendor_unchanged_eas": 0,
            "caution": cached.get("notice"),
            "chart": None,
        }
    selected_path = SELECTED_PORTFOLIO_ROOT / "selected-portfolio-results.json"
    if selected_path.exists() and mode in {"standard", "current"}:
        data = json.loads(selected_path.read_text(encoding="utf-8-sig"))
        key = "selected_portfolio" if mode == "standard" else "same_12_all_current"
        combined = data[key]
        chart = SELECTED_PORTFOLIO_ROOT / "Charts" / "SELECTED PORTFOLIO - equity comparison.png"
        return {
            "available": True,
            "tested_eas": len(data.get("per_ea", [])),
            "initial": float(combined["starting_balance"]),
            "final": float(combined["final_balance"]),
            "net": float(combined["net_profit"]),
            "return_pct": float(combined["return_pct"]),
            "profit_factor": float(combined["profit_factor"]),
            "win_rate_pct": float(combined["win_rate_pct"]),
            "trades": int(combined["trades"]),
            "realized_balance_dd_pct": float(combined["realized_dd_pct"]),
            "sharpe_ratio": float(combined["sharpe_ratio"]),
            "recovery_factor": float(combined["recovery_factor"]),
            "verdict": "PROFITABLE LOCKED-YEAR OVERLAY",
            "period": f"{combined['start_date']} to {combined['end_date']}",
            "mode": mode,
            "label": "Applied per-EA configuration" if mode == "standard" else "Original audited 12 — original exits",
            "individually_filtered_eas": sum(1 for value in data.get("selected_setup", {}).values() if value == "dynamic-only") if mode == "standard" else 0,
            "safe_by_design_eas": sum(1 for product in get_sellable_catalog() if product.recommended_safe_mode),
            "dynamic_by_design_eas": sum(1 for product in get_sellable_catalog() if product.recommended_dynamic_mode),
            "vendor_unchanged_eas": 0,
            "caution": "Arithmetic overlay of separate locked MT5 tests; not a native shared-margin simultaneous run.",
            "chart": chart if chart.exists() else None,
        }
    modes_path = FILTERED_AUDIT_ROOT / "deployment-mode-results.json"
    path = modes_path if modes_path.exists() else FILTERED_AUDIT_ROOT / "portfolio-results.json"
    chart = FILTERED_AUDIT_ROOT / "selected-portfolio-equity.png"
    if not path.exists():
        return {"available": False, "chart": None}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    combined = data.get(mode, data.get("combined", {}))
    return {
        "available": True,
        "tested_eas": int(combined["tested_eas"]),
        "initial": float(combined["initial"]),
        "final": float(combined["final"]),
        "net": float(combined["net"]),
        "return_pct": float(combined["return_pct"]),
        "profit_factor": float(combined["profit_factor"]),
        "win_rate_pct": float(combined["win_rate_pct"]),
        "trades": int(combined["trades"]),
        "realized_balance_dd_pct": float(combined["realized_balance_dd_pct"]),
        "verdict": "PROFITABLE ONE-YEAR OVERLAY",
        "period": str(combined.get("period", "2025-08-11 to 2026-08-21")),
        "mode": mode,
        "label": str(combined.get("label", "Standard current selective configuration")),
        "individually_filtered_eas": int(combined.get("individually_filtered_eas", 3)),
        "safe_by_design_eas": int(combined.get("safe_by_design_eas", 1)),
        "vendor_unchanged_eas": int(combined.get("vendor_unchanged_eas", 2)),
        "caution": combined.get("caution"),
        "chart": chart if chart.exists() else None,
    }


def _portfolio_monte_carlo(period: str = DEFAULT_PERIOD) -> dict[str, Any]:
    cached = load_portfolio_summary("standard", period)
    if not cached or not cached.get("monte_carlo") or cached.get('is_current_configuration') is False:
        return {"available": False}
    return {"available": True, **cached["monte_carlo"]}


def _cached_portfolio_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for option in PERIOD_OPTIONS:
        payload = load_portfolio_summary("standard", option["value"])
        if payload and payload.get("stats"):
            stats = payload["stats"]
            rows.append({"key": option["value"], "label": option["label"], **stats,
                         "sharpe_ratio": portfolio_sharpe("standard", option["value"], stats)})
    return rows


@app.get("/store", response_class=HTMLResponse)
async def storefront(request: Request) -> HTMLResponse:
    products = [product for product in _display_catalog() if not product.website_only]
    ranked_products = sorted(
        products,
        key=lambda product: product.one_year_return_pct if product.one_year_return_pct is not None else float("-inf"),
        reverse=True,
    )
    featured = ranked_products[:4]
    validated = sum(1 for product in products if product.evidence and product.evidence.status == "Validated evidence")
    context = _base_context(request, "store") | {
        "featured": featured,
        "ranked_products": ranked_products,
        "validated_count": validated,
        "asset_count": len({product.asset_group for product in products}),
        "portfolio": _portfolio_audit(),
        "package_url": "/pricing" if store_enabled() else package_buy_url("Complete Available EA Portfolio", 1990),
        "package_price": package_sale_cents() / 100 if store_enabled() else 1990,
    }
    return templates.TemplateResponse(request=request, name="home.html", context=context)


@app.get("/eas", response_class=HTMLResponse)
async def catalogue(
    request: Request,
    q: str = Query(default="", max_length=80),
    asset: str = Query(default="all", pattern=r"^(all|metals|indices|crypto|forex|stocks)$"),
    symbol: str = Query(default="all", max_length=20),
    evidence: str = Query(default="all", pattern=r"^(all|validated|research|experimental)$"),
    phase: str = Query(default="all", pattern=r"^(all|live|paused|review)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
    sort: str = Query(
        default="recommended",
        pattern=r"^(recommended|pf-desc|win-desc|dd-asc|return-desc|sharpe-desc|recovery-desc|trades-desc|name-asc)$",
    ),
) -> HTMLResponse:
    all_products = _display_catalog(period)
    catalogue_order = {product.slug: index for index, product in enumerate(all_products)}
    products = list(all_products)
    if phase != 'all':
        products=[p for p in products if review_data()['by_slug'].get(p.slug,{}).get('phase') == phase]
    query = q.strip().lower()
    selected_symbol = symbol.strip().upper()
    if query:
        products = [
            product
            for product in products
            if query in " ".join([product.label, product.strategy, product.canonical, product.tagline]).lower()
        ]
    if asset != "all":
        products = [product for product in products if product.asset_group == asset]
    if selected_symbol != "ALL":
        products = [product for product in products if product.canonical.upper() == selected_symbol]
    if evidence != "all":
        products = [
            product
            for product in products
            if product.evidence and (product.evidence.status.lower().startswith(evidence)
                or (evidence == 'experimental' and product.evidence.status.startswith('User-approved')))
        ]
    sort_rules = {
        "pf-desc": (lambda product: product.evidence.profit_factor if product.evidence else float("-inf"), True),
        "win-desc": (lambda product: product.evidence.win_rate_pct if product.evidence else float("-inf"), True),
        "dd-asc": (lambda product: product.evidence.drawdown_pct if product.evidence else float("inf"), False),
        "return-desc": (lambda product: product.evidence.return_pct if product.evidence else float("-inf"), True),
        "sharpe-desc": (lambda product: product.evidence.sharpe_annualized if product.evidence and product.evidence.sharpe_annualized is not None else float("-inf"), True),
        "recovery-desc": (lambda product: product.evidence.recovery_factor if product.evidence and product.evidence.recovery_factor is not None else float("-inf"), True),
        "trades-desc": (lambda product: product.evidence.trades if product.evidence else -1, True),
        "name-asc": (lambda product: product.label.lower(), False),
    }
    if sort in sort_rules:
        sort_key, reverse = sort_rules[sort]
        products.sort(key=sort_key, reverse=reverse)
    context = _base_context(request, "catalogue") | {
        "products": products,
        "query": q,
        "selected_asset": asset,
        "selected_symbol": selected_symbol.lower(),
        "selected_evidence": evidence,
        "selected_phase": phase,
        "selected_sort": sort,
        "selected_period": period,
        "period_options": PERIOD_OPTIONS,
        "result_count": len(products),
        "groups": Counter(product.asset_group for product in all_products),
        "symbols": Counter(product.canonical for product in all_products),
        "catalogue_order": catalogue_order,
    }
    return templates.TemplateResponse(request=request, name="catalogue.html", context=context)


@app.get('/ea-review', response_class=HTMLResponse)
async def reviewed_eas(request: Request, phase: str=Query(default='all',pattern=r'^(all|live|paused|review)$'), q: str=Query(default='',max_length=80)):
    data=review_data()
    rows=[r for r in data['rows'] if (phase=='all' or r['phase']==phase) and q.lower().strip() in (r['label']+' '+r['canonical']).lower()]
    return templates.TemplateResponse(request=request, name='ea_review.html', context=_base_context(request,'review') | dict(review_rows=rows, selected_phase=phase, query=q, review_version=data['version']))


@app.get('/api/ea-review')
async def reviewed_eas_api():
    return {k:v for k,v in review_data().items() if k != 'by_slug'}


@app.get("/eas/{slug}", response_class=HTMLResponse)
async def product_detail(
    request: Request,
    slug: str,
    mode: str | None = Query(default=None, pattern=r"^(standard|safe|dynamic)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
) -> HTMLResponse:
    product = get_product(slug)
    if product is None:
        raise HTTPException(status_code=404, detail="EA not found")
    if period not in product.supported_evidence_periods:
        return RedirectResponse(f"/eas/{product.slug}?period=1y", status_code=302)
    if mode is None:
        mode = _recommended_mode(product)
    related = [
        item for item in _display_catalog(period) if item.slug != product.slug and item.asset_group == product.asset_group
    ][:3]
    if mode == "safe" and not product.safe_filter_supported:
        mode = "standard"
    if mode == "dynamic" and not product.dynamic_mode_supported:
        mode = "standard"
    display_evidence = (
        product.safe_evidence
        if mode == "safe"
        else product.dynamic_evidence
        if mode == "dynamic"
        else product.evidence
    )
    is_news_pulse = product.label.startswith("News Pulse ")
    cached = load_news_summary(product.slug, period) if is_news_pulse else load_product_summary(product.slug, mode, period)
    if cached and cached.get("stats") and display_evidence is not None:
        stats = cached["stats"]
        display_evidence = display_evidence.model_copy(
            update={
                "sharpe_annualized": product_sharpe(product.slug, "standard" if is_news_pulse else mode, period, stats),
                "label": cached.get("evidence_label") or f"Precomputed {next(option['label'] for option in PERIOD_OPTIONS if option['value'] == period)} — active recommended configuration",
                "period": str(cached["period"]),
                "return_pct": float(stats.get("return_pct") or 0),
                "profit_factor": float(stats.get("profit_factor") or 0),
                "win_rate_pct": float(stats.get("win_rate_pct") or 0),
                "drawdown_pct": float(stats.get("max_drawdown_pct") or 0),
                "trades": int(stats.get("trades") or 0),
                "sharpe_ratio": stats.get("sharpe_ratio"),
                "recovery_factor": stats.get("recovery_factor"),
                "max_win_streak": stats.get("max_win_streak"),
                "max_loss_streak": stats.get("max_loss_streak"),
                "history_quality": str(cached.get("history_quality") or "Native MT5 report"),
                "source_note": str(cached.get("notice")),
                "status": cached.get("evidence_status", display_evidence.status),
            }
        )
    context = _base_context(request, "catalogue") | {
        "product": product,
        "related": related,
        "selected_mode": mode,
        "selected_period": period,
        "period_options": tuple(option for option in PERIOD_OPTIONS
                                if option["value"] in product.supported_evidence_periods),
        "display_evidence": display_evidence,
        "is_news_pulse": is_news_pulse,
        "streak_stats": (cached or {}).get("stats", {}),
    }
    return templates.TemplateResponse(request=request, name="detail.html", context=context)


@app.get("/portfolios", response_class=HTMLResponse)
async def portfolios_page(request: Request, status: str = Query(default="all", pattern=r"^(all|active|disabled)$"),
                          period: str = Query(default="1y", pattern=r"^(3m|6m|1y|3y|5y)$")) -> HTMLResponse:
    publication = portfolio_catalog()
    return templates.TemplateResponse(request=request, name="portfolios.html", context=_base_context(request, "portfolios") | {
        "publication": publication, "status_labels": PORTFOLIO_STATUSES, "selected_status": status,
        "period_labels": PORTFOLIO_PERIODS, "selected_period": period,
        "portfolios": [p for p in publication['portfolios'] if status == 'all' or p['status'] == status],
    })


def portfolio_risk_options(risk_mode: str = Query(default='recorded',pattern=r'^(recorded|fixed|percent)$'),
        risk_value: float = 50., initial_balance: float = 10000., news_risk_percent: float = .10,
        daily_limit_mode: str = Query(default='off',pattern=r'^(off|fixed|percent)$'), daily_limit_value: float = 0.) -> dict:
    return dict(risk_mode=risk_mode,risk_value=risk_value,initial_balance=initial_balance,
                news_risk_percent=news_risk_percent,daily_limit_mode=daily_limit_mode,daily_limit_value=daily_limit_value)


@app.get("/portfolios/{slug}", response_class=HTMLResponse)
async def portfolio_detail(request: Request, slug: str, period: str | None = None,
                           risk_options: dict = Depends(portfolio_risk_options)) -> HTMLResponse:
    profile = portfolio_by_slug(slug)
    if profile is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    try:
        history = await run_in_threadpool(portfolio_scenario, profile, period or '1y', **risk_options)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if history is None:
        raise HTTPException(status_code=404, detail="This portfolio has no evidence for that period; another portfolio's result is not substituted.")
    return templates.TemplateResponse(request=request, name="portfolio_detail.html", context=_base_context(request, "portfolios") | {
        "publication": portfolio_catalog(), "profile": profile, "history": history,
        "period_labels": PORTFOLIO_PERIODS, "selected_period": history['id'],
        "risk_options": risk_options,
    })


@app.get("/portfolios/{slug}/history", response_class=HTMLResponse)
async def portfolio_history_panel(request: Request, slug: str,
        period: str = Query(default="1y", pattern=r"^(3m|6m|1y|3y|5y)$"), compact: bool = False,
        risk_options: dict = Depends(portfolio_risk_options)) -> HTMLResponse:
    profile = portfolio_by_slug(slug)
    if profile is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    try:
        history = await run_in_threadpool(portfolio_scenario, profile, period, **risk_options)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if history is None:
        raise HTTPException(status_code=404, detail="Period not published")
    return templates.TemplateResponse(request=request, name="partials/portfolio_history.html", context={
        "profile": profile, "history": history, "compact": compact,
    })


@app.get("/api/portfolios")
async def api_portfolios() -> JSONResponse:
    return JSONResponse(portfolio_catalog())


@app.get("/api/portfolios/{slug}")
async def api_portfolio_details(slug: str, period: str | None = Query(default=None, pattern=r"^(3m|6m|1y|3y|5y)$"),
                               risk_options: dict = Depends(portfolio_risk_options)) -> JSONResponse:
    profile = portfolio_by_slug(slug)
    if profile is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    try:
        history = await run_in_threadpool(portfolio_scenario,profile,period or '1y',**risk_options)
    except ValueError as error:
        raise HTTPException(status_code=422,detail=str(error)) from error
    if period or risk_options['risk_mode']!='recorded':
        return JSONResponse(history)
    return JSONResponse(profile)


@app.get("/portfolio", response_class=HTMLResponse)
async def portfolio(
    request: Request,
    mode: str = Query(default="standard", pattern=r"^(standard|current|safe)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
) -> HTMLResponse:
    products = [product for product in _display_catalog(period) if not product.website_only]
    audit_path = STORE_ROOT / "data" / "portfolio-consistency-audit.json"
    consistency_audit = json.loads(audit_path.read_text(encoding="utf-8-sig")) if audit_path.is_file() else None
    groups: dict[str, list[Product]] = {}
    for product in products:
        groups.setdefault(product.category, []).append(product)
    context = _base_context(request, "portfolio") | {
        "product_count": len(products),  # Archived evidence scope, not the expanded installer.
        "products": products,
        "groups": groups,
        "portfolio": _portfolio_audit("standard", period),
        "standard_portfolio": _portfolio_audit("standard", period),
        "adaptive_portfolio_5y": _portfolio_audit("standard", "5y"),
        "monte_carlo": _portfolio_monte_carlo(period),
        "selected_mode": "standard",
        "selected_period": period,
        "period_options": PERIOD_OPTIONS,
        "portfolio_period_rows": _cached_portfolio_rows(),
        "consistency_audit": consistency_audit,
        "full_price": sum(sale_cents(product) for product in products) / 100 if store_enabled() else sum(product.price for product in products),
        "package_price": package_sale_cents() / 100 if store_enabled() else 1990,
        "package_url": "/pricing" if store_enabled() else package_buy_url("Complete Available EA Portfolio", 1990),
    }
    return templates.TemplateResponse(request=request, name="portfolio.html", context=context)


@app.get("/pricing", response_class=HTMLResponse)
async def pricing(request: Request) -> HTMLResponse:
    # Owner 2026-11-09: the site is research only, with no prices or offers. Old /pricing links land on the research home.
    if not store_enabled():
        return RedirectResponse(url="/store", status_code=307)
    products = get_sellable_catalog()
    if not store_enabled():
        return templates.TemplateResponse(request=request, name="pricing.html", context=_legacy_pricing_context(request, products))
    cheapest = min((product for product in products), key=lambda product: product.price, default=None)
    packages = [
        {
            "name": "Choose one EA",
            "price": f"From {money(sale_cents(cheapest) / 100)}" if cheapest else "—",
            "was": f"From {money(cheapest.price)}" if cheapest else "",
            "description": "One compiled EA with its active SET, online license activation and a one-click install BAT.",
            "features": ["1 live + 1 demo MT5 account", "Compiled EX5 and SET", "12 months of updates", "Pay in USDT (TRC20 or BEP20)"],
            "action": {"type": "link", "url": "/eas", "label": "Browse the EAs"},
            "featured": False,
        },
        {
            "name": "Buy 3, get 1 free",
            "price": "4 for 3",
            "was": "",
            "description": "For every 4 bots in your cart the cheapest one is free — applied automatically at checkout.",
            "features": ["You choose all 4 bots", "Cheapest of every 4 is free", "8 bots = 2 free, 12 bots = 3 free", "Shown on the cart and the order"],
            "action": {"type": "link", "url": "/cart", "label": "Open the cart"},
            "featured": True,
        },
        {
            "name": "Complete Available Portfolio",
            "price": money(package_sale_cents() / 100),
            "was": "$1,990",
            "description": f"All {len(products)} currently available EAs. Development builds are excluded.",
            "features": ["All available EAs and presets", "One install BAT per EA", "1 live + 1 demo MT5 account each", "Applied when every EA is in the cart"],
            "action": {"type": "add-all", "url": "/cart/add-all", "label": "Add all EAs to the cart"},
            "featured": False,
        },
    ]
    context = _base_context(request, "pricing") | {
        "packages": packages,
        "individual_total": sum(sale_cents(product) for product in products) / 100,
        "package_price": package_sale_cents() / 100,
    }
    return templates.TemplateResponse(request=request, name="pricing_store.html", context=context)


def _legacy_pricing_context(request: Request, products: list) -> dict:
    """Pre-store /pricing (WhatsApp checkout, list prices), served while CALYX_STORE_ENABLED is off."""
    packages = [
        {
            "name": "Choose one EA",
            "price": "From $149",
            "description": "One compiled EA, its active BAT preset and installation guidance.",
            "features": ["1 live + 1 demo MT5 account", "Compiled EX5 and SET", "12 months of updates", "WhatsApp setup support"],
            "url": package_buy_url("Individual EA License", 149),
            "featured": False,
        },
        {
            "name": "Choose 3 + bonus EA",
            "price": "$499",
            "description": "Choose any three available EAs and receive one additional available EA selected by us at no extra cost.",
            "features": ["4 EA licenses in total", "You choose the first 3", "One random available bonus EA", "WhatsApp compatibility check"],
            "url": package_buy_url("Choose 3 plus Random Bonus EA", 499),
            "featured": True,
        },
        {
            "name": "Complete Available Portfolio",
            "price": "$1,990",
            "description": f"All {len(products)} currently available EAs. Development builds are excluded.",
            "features": ["All available EAs and presets", "Installer and symbol mapping", "1 live + 1 demo MT5 account", "Priority WhatsApp setup support"],
            "url": package_buy_url("Complete Available EA Portfolio", 1990),
            "featured": False,
        },
    ]
    return _base_context(request, "pricing") | {
        "packages": packages,
        "individual_total": sum(product.price for product in products),
        "package_price": 1990,
    }


@app.get("/risk", response_class=HTMLResponse)
async def risk(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="risk.html",
        context=_base_context(request, "risk") | {"portfolio": _portfolio_audit()},
    )


@app.get("/", response_class=HTMLResponse)
@app.get("/live", response_class=HTMLResponse)
async def live_portfolio(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="live.html",
        context=_base_context(request, "live"),
    )


@app.get("/evidence/{slug}.png", name="evidence_chart")
async def evidence_chart(slug: str) -> FileResponse:
    product = get_product(slug)
    if product is None or product.evidence is None or product.evidence.chart_path is None:
        raise HTTPException(status_code=404, detail="Evidence chart not found")
    path = product.evidence.chart_path.resolve()
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Evidence chart not found")
    return FileResponse(
        path,
        media_type="image/png",
        filename=f"{slug}-equity.png",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/api/evidence/{slug}/series", name="evidence_series")
async def evidence_series(
    slug: str,
    mode: str = Query(default="standard", pattern=r"^(standard|safe|dynamic|compare)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
) -> JSONResponse:
    product = get_product(slug)
    if product is None or product.evidence is None:
        raise HTTPException(status_code=404, detail="Evidence series not found")
    if period not in product.supported_evidence_periods:
        raise HTTPException(status_code=422, detail="This research listing supports only 6m and 1y evidence.")
    if mode == "safe" and not product.safe_filter_supported:
        raise HTTPException(status_code=409, detail="This vendor binary does not support embedded Safe mode")
    if mode == "dynamic" and not product.dynamic_mode_supported:
        raise HTTPException(status_code=409, detail="This EA has no saved Dynamic London configuration")
    if product.label.startswith("News Pulse "):
        if load_news_summary(product.slug, period) is None:
            raise HTTPException(status_code=503, detail=f"The verified {period} News Pulse evidence is not ready yet.")
    selected_mode = "standard" if mode == "compare" else mode
    payload = load_product_cache(product.slug, selected_mode, period)
    if payload is None:
        raise HTTPException(status_code=503, detail=f"The {period} {selected_mode} evidence cache is not ready yet.")
    payload["stats"] = {**payload["stats"], "sharpe_annualized": product_sharpe(product.slug, selected_mode, period, payload["stats"])}
    if mode == "compare":
        payload["datasets"] = [
            {"label": 'Standard' if product.standard_mode_label=='Standard mode' else product.standard_mode_label, "color": "#7ef7c7", "series": payload["series"], "stats": payload["stats"], "trades": payload["trades"]}
        ]
        for cache_mode,supported,label,color in (
            ('safe',product.safe_filter_supported,product.safe_mode_label,'#68a7ff'),
            ('dynamic',product.dynamic_mode_supported,product.dynamic_mode_label,'#f2bd5b'),
        ):
            if not supported: continue
            comparison=load_product_cache(product.slug,cache_mode,period)
            if comparison is not None:
                payload['datasets'].append(dict(label=label,color=color,series=comparison['series'],
                    stats={**comparison['stats'],'sharpe_annualized':product_sharpe(product.slug,cache_mode,period,comparison['stats'])},
                    trades=comparison['trades']))
    return JSONResponse(
        payload,
        headers={"Cache-Control": "public, max-age=300", "X-Evidence-Cache": "HIT"},
    )


@app.get("/api/evidence/{slug}/risk-series", name="evidence_risk_series")
async def evidence_risk_series(
    slug: str,
    mode: str = Query(default="standard", pattern=r"^(standard|safe|dynamic)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
) -> JSONResponse:
    product = get_product(slug)
    if product is None or product.evidence is None:
        raise HTTPException(status_code=404, detail="EA not found")
    if period not in product.supported_evidence_periods:
        raise HTTPException(status_code=422, detail="This research listing supports only 6m and 1y evidence.")
    if product.label.startswith("News Pulse "):
        mode = "standard"
    summary = load_product_summary(product.slug, mode, period)
    data = risk_series(product.slug, mode, period, (summary or {}).get("stats"))
    if data is None:
        raise HTTPException(status_code=503, detail=f"The {period} {mode} evidence cache is not ready yet.")
    data["sharpe_annualized"] = product_sharpe(product.slug, mode, period, (summary or {}).get("stats"))
    return JSONResponse(data, headers={"Cache-Control": "public, max-age=300"})


@app.post("/api/evidence/{slug}/refresh", name="refresh_evidence")
async def refresh_evidence(slug: str) -> JSONResponse:
    if get_product(slug) is None:
        raise HTTPException(status_code=404, detail="EA not found")
    raise HTTPException(
        status_code=410,
        detail="Custom MT5 date-range refreshes were retired. Use the fixed 6m, 1y, 3y or 5y evidence cache.",
    )


@app.get("/api/evidence/jobs/{job_id}", name="evidence_job")
async def evidence_job(job_id: str) -> JSONResponse:
    job = mt5_evidence_jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Evidence job not found")
    return JSONResponse(job, headers={"Cache-Control": "no-store"})


@app.get("/api/evidence/jobs/{job_id}/trades/{trade_number}/chart", name="evidence_trade_chart")
async def evidence_trade_chart(job_id: str, trade_number: int) -> JSONResponse:
    trade = mt5_evidence_jobs.get_trade(job_id, trade_number)
    if trade is None:
        raise HTTPException(status_code=404, detail="Fresh MT5 trade not found. Run Update from MT5 first.")
    try:
        opened = datetime.fromisoformat(str(trade["open_time"])).replace(tzinfo=timezone.utc)
        closed = datetime.fromisoformat(str(trade["close_time"])).replace(tzinfo=timezone.utc)
        duration = max(closed - opened, timedelta(minutes=5))
        timeframe = "M1" if duration <= timedelta(hours=3) else "M5" if duration <= timedelta(days=1) else "M15"
        padding = max(timedelta(minutes=30), min(duration / 4, timedelta(days=1)))
        market = live_mt5.price_bars(str(trade["symbol"]), timeframe, opened - padding, closed + padding)
    except (KeyError, TypeError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return JSONResponse(
        {**market, "trade": trade},
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get(
    "/api/evidence/{slug}/verified-trades/{trade_number}/chart",
    name="verified_news_trade_chart",
)
async def verified_news_trade_chart(slug: str, trade_number: int) -> JSONResponse:
    payload = _verified_news_payload(slug)
    if payload is None:
        raise HTTPException(status_code=404, detail="Verified News Pulse evidence not found.")
    trade = next(
        (
            dict(row)
            for row in payload.get("trades", [])
            if int(row.get("number", -1)) == trade_number
        ),
        None,
    )
    if trade is None:
        raise HTTPException(status_code=404, detail="Verified News Pulse trade not found.")
    try:
        opened = datetime.fromisoformat(str(trade["open_time"])).replace(tzinfo=timezone.utc)
        closed = datetime.fromisoformat(str(trade["close_time"])).replace(tzinfo=timezone.utc)
        duration = max(closed - opened, timedelta(minutes=5))
        timeframe = "M1" if duration <= timedelta(hours=3) else "M5" if duration <= timedelta(days=1) else "M15"
        padding = max(timedelta(minutes=30), min(duration / 4, timedelta(days=1)))
        market = live_mt5.price_bars(str(trade["symbol"]), timeframe, opened - padding, closed + padding)
    except (KeyError, TypeError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return JSONResponse(
        {**market, "trade": trade},
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/api/evidence/{slug}/cached-trades/{period}/{trade_number}/chart", name="cached_evidence_trade_chart")
async def cached_evidence_trade_chart(
    slug: str,
    period: str,
    trade_number: int,
    mode: str = Query(default="standard", pattern=r"^(standard|safe|dynamic)$"),
) -> JSONResponse:
    try:
        validate_period(period)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    product = get_product(slug)
    if product is None or period not in product.supported_evidence_periods:
        raise HTTPException(status_code=404, detail="Evidence period not available for this EA.")
    trade = load_cached_trade(slug, mode, period, trade_number)
    if trade is None:
        raise HTTPException(status_code=404, detail="Cached MT5 trade not found.")
    try:
        opened = datetime.fromisoformat(str(trade["open_time"])).replace(tzinfo=timezone.utc)
        closed = datetime.fromisoformat(str(trade["close_time"])).replace(tzinfo=timezone.utc)
        duration = max(closed - opened, timedelta(minutes=5))
        timeframe = "M1" if duration <= timedelta(hours=3) else "M5" if duration <= timedelta(days=1) else "M15"
        padding = max(timedelta(minutes=30), min(duration / 4, timedelta(days=1)))
        market = live_mt5.price_bars(str(trade["symbol"]), timeframe, opened - padding, closed + padding)
    except (KeyError, TypeError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return JSONResponse({**market, "trade": trade}, headers={"Cache-Control": "no-store"})


@app.get("/portfolio/equity.png", name="portfolio_chart")
async def portfolio_chart() -> FileResponse:
    audit = _portfolio_audit()
    path: Path | None = audit.get("chart")
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="Portfolio chart not found")
    return FileResponse(
        path,
        media_type="image/png",
        filename="active-bat-portfolio-equity.png",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/api/portfolio/equity-series", name="portfolio_equity_series")
async def api_portfolio_equity_series(
    mode: str = Query(default="standard", pattern=r"^(standard)$"),
    period: str = Query(default=DEFAULT_PERIOD, pattern=r"^(6m|1y|3y|5y)$"),
) -> JSONResponse:
    payload = load_portfolio_cache(mode, period)
    if payload is None:
        raise HTTPException(status_code=503, detail=f"The recommended portfolio {period} cache is not ready yet.")
    # Keep the previous profile in the private cache for audits and broker
    # comparisons, but publish only the approved Recommended Adaptive view.
    payload.pop("datasets", None)
    payload["stats"] = {**payload["stats"], "sharpe_ratio": portfolio_sharpe(mode, period, payload["stats"])}
    for row in payload.get("included_eas", []):
        row.pop("current", None)
    return JSONResponse(
        payload,
        headers={"Cache-Control": "public, max-age=300", "X-Evidence-Cache": "HIT"},
    )


@app.get("/api/eas")
async def api_eas() -> JSONResponse:
    payload = [product.model_dump(mode="json") for product in _display_catalog()]
    for product in payload:
        evidence = product.get("evidence")
        if evidence:
            evidence.pop("chart_path", None)
            evidence["series_url"] = f"/api/evidence/{product['slug']}/series"
        safe_evidence = product.get("safe_evidence")
        if safe_evidence:
            safe_evidence.pop("chart_path", None)
            safe_evidence["series_url"] = f"/api/evidence/{product['slug']}/series?mode=safe"
        dynamic_evidence = product.get("dynamic_evidence")
        if dynamic_evidence:
            dynamic_evidence.pop("chart_path", None)
            dynamic_evidence["series_url"] = f"/api/evidence/{product['slug']}/series?mode=dynamic"
    return JSONResponse(payload)


@app.get("/api/evidence-cache/manifest")
async def api_evidence_cache_manifest() -> JSONResponse:
    manifest = cache_manifest()
    if manifest is None:
        raise HTTPException(status_code=503, detail="Evidence cache generation has not completed.")
    return JSONResponse(manifest, headers={"Cache-Control": "public, max-age=300", "X-Evidence-Cache": "HIT"})


@app.get("/strategy-health", response_class=HTMLResponse)
async def strategy_health_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="strategy_health.html", context=_base_context(request, "health"))


@app.get("/api/strategy-health", name="strategy_health_board")
async def strategy_health_board() -> JSONResponse:
    board = load_health_board()
    if board is None:
        raise HTTPException(status_code=503, detail="The strategy health board has not been built yet.")
    return JSONResponse(board, headers={"Cache-Control": "public, max-age=300"})


@app.get("/api/strategy-health/{slug}", name="strategy_health_detail")
async def strategy_health_detail(slug: str) -> JSONResponse:
    detail = load_health_detail(slug)
    if detail is None:
        raise HTTPException(status_code=404, detail="Unknown strategy.")
    return JSONResponse(detail, headers={"Cache-Control": "public, max-age=300"})


_prop_limiter = SlidingWindowLimiter(limit=20, window_seconds=60)


@app.get("/prop-simulator", response_class=HTMLResponse)
async def prop_simulator(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="prop_simulator.html",
                                      context=_base_context(request, "prop"))


@app.get("/api/prop-sim/catalog", name="prop_sim_catalog")
async def prop_sim_catalog() -> JSONResponse:
    payload = await run_in_threadpool(catalog_payload)
    return JSONResponse(payload, headers={"Cache-Control": "public, max-age=300"})


@app.post("/api/prop-sim/run", name="prop_sim_run")
async def prop_sim_run(request: Request) -> JSONResponse:
    client = request.client.host if request.client else "unknown"
    if not _prop_limiter.allow(client):
        return JSONResponse({"detail": "Too many simulations. Please wait a minute and try again."}, status_code=429)
    raw = await request.body()
    if len(raw) > 20_000:
        return JSONResponse({"detail": "Request too large."}, status_code=413)
    try:
        req = SimRequest.model_validate_json(raw)
    except PydanticValidationError as exc:
        errors = [f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}" for err in exc.errors()[:6]]
        return JSONResponse({"detail": "Invalid simulation settings.", "errors": errors}, status_code=422)
    try:
        result = await run_in_threadpool(run_simulation, req)
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=422)
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@app.get("/api/health")
async def api_health() -> dict[str, Any]:
    products = get_catalog()
    sellable = get_sellable_catalog()
    live_state = live_mt5.snapshot()
    manifest = cache_manifest() or {}
    return {
        "status": "ok",
        "catalogue_source": str(INSTALLER_PATH),
        "active_entries": len(products),
        "available_entries": len(get_website_catalog()),
        "sellable_entries": len(sellable),
        "experimental_entries": sum(p.website_only for p in products),
        "development_entries": len(get_development_catalog()),
        "whatsapp_checkout": True,
        "live_mt5_telemetry": bool(live_state["connected"]),
        "live_mt5_last_update": live_state["last_update"],
        "evidence_cache_generated_at": manifest.get("generated_at"),
        "evidence_cache_recommended_eas": manifest.get("recommended_ea_count"),
        "evidence_cache_failures": len(manifest.get("failures", [])),
    }


@app.get("/api/live/portfolio")
async def api_live_portfolio() -> JSONResponse:
    return JSONResponse(
        live_mt5.snapshot(),
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.exception_handler(404)
async def not_found(request: Request, _exc: Exception) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="404.html",
        context=_base_context(request, "") | {},
        status_code=404,
    )


# Direct checkout (USDT), license activation, downloads and the /admin panel live in app/store/.
store_integration.install(app, templates, _base_context)
