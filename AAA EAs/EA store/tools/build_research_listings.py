"""Website evidence caches for the research listings added 2026-12-09 (app/research_products.py EAS_20261209), from the standalone
native MT5 period runs of tools/research_listing_runs.py. Same cache format as Merge 1Step 60d Search 2026-11-10/build_web.py.
Active portfolio caches and the canonical installer must stay byte-identical (asserted). Run from AAA EAs/EA store:
    uv run python tools/build_research_listings.py
A period without a finished run is skipped (never invented); a listing appears on the website only when its 1y cache exists.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT.parent / "Calyx Research Pipeline"))
import buy_hold  # noqa: E402
import health_sync as H  # noqa: E402
import research_listing_runs as R  # noqa: E402
from app.research_products import EAS_20261209, NOTE_RAW  # noqa: E402

CACHE = ROOT / "data" / "evidence-cache" / "v1"
SOURCE = "native-mt5-research-listings-20261209"
NAMES = {"6m": "Last 6 months", "1y": "Last 1 year", "3y": "Last 3 years", "5y": "Last 5 years"}


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, allow_nan=False), encoding="utf-8")


def iso(v: str) -> str:
    return str(v).replace(" ", "T")[:19] + "+00:00"


def streaks(xs):
    best = {True: 0, False: 0}; cur = 0; last = None
    for w in xs:
        cur = cur + 1 if w == last else 1; last = w; best[w] = max(best[w], cur)
    return best[True], best[False]


def main() -> int:
    active = [H.PKG / "_Auto Deploy" / "Install-BMTradingPortfolio.ps1"] + list((CACHE / "portfolio").rglob("*.json"))
    before = {str(p): sha(p) for p in active}
    release, missing = [], []
    for slug, m in EAS_20261209.items():
        end = R.GOTOBI_END if slug == "usdjpy-gotobi" else R.END
        periods = R.GOTOBI_PERIODS if slug == "usdjpy-gotobi" else R.PERIODS
        risk = H.RISK[slug]
        for period, start in periods.items():
            d = R.OUT / slug; name = f"{slug}-{period}"
            meta_p, trades_p, met_p, rep = d / f"{period}.meta.json", d / f"{name}.trades.json", d / f"{name}.metrics.json", d / f"{name}.htm.gz"
            if not (meta_p.is_file() and trades_p.is_file() and met_p.is_file() and rep.is_file()):
                missing.append(f"{slug} {period}"); continue
            run = json.loads(meta_p.read_text(encoding="utf-8")); met = json.loads(met_p.read_text(encoding="utf-8"))
            assert run["start"] == start.isoformat() and run["end_exclusive"] == end.isoformat(), (slug, period)
            T = sorted(json.loads(trades_p.read_text(encoding="utf-8")), key=lambda t: (t["close_time"], t["open_time"]))
            init = float(met.get("initial_balance") or 10_000.0); bal = init
            last_day = (end - timedelta(days=1)).isoformat()
            fx = slug == "usdjpy-gotobi"; pip = 0.01 if fx else 1.0
            trades = []; series = [dict(time=start.isoformat() + "T00:00:00+00:00", balance=bal)]
            for i, t in enumerate(T, 1):
                r = t["net_profit"] / (risk / 100 * bal); bal += t["net_profit"]
                move = (t["close_price"] - t["open_price"]) * (1 if t["side"] == "Long" else -1)
                trades.append(dict(t, number=i, ea=m["label"], open_time=iso(t["open_time"]), close_time=iso(t["close_time"]), fees=0.0,
                                   price_move=round(move / pip, 4), price_move_unit="pips" if fx else "points", pip_size=pip,
                                   estimated_r=round(r, 4), estimated_risk_cash=None, configured_risk_pct=risk, r_is_estimate=True,
                                   cache_slug=slug, cache_mode="standard", cache_period=period))
                series.append(dict(time=iso(t["close_time"]), balance=round(bal, 2)))
            series.append(dict(time=end.isoformat() + "T00:00:00+00:00", balance=round(bal, 2)))
            if met.get("final_balance") is not None:
                assert abs(bal - float(met["final_balance"])) < 0.05 + 0.01 * len(T), (slug, period, bal, met["final_balance"])
            gw = sum(t["net_profit"] for t in T if t["net_profit"] > 0); gl = -sum(t["net_profit"] for t in T if t["net_profit"] < 0)
            pk = b2 = init; cdd = 0.0
            for t in T:
                b2 += t["net_profit"]; pk = max(pk, b2); cdd = max(cdd, (pk - b2) / pk * 100)
            ws, ls = streaks([t["net_profit"] > 0 for t in T])
            eqdd = buy_hold.relative_equity_dd(rep)
            stats = dict(initial_balance=init, final_balance=round(bal, 2), net_profit=round(bal - init, 2), return_pct=round((bal - init) / init * 100, 4),
                         profit_factor=round(gw / gl, 4) if gl else None, win_rate_pct=round(100 * sum(t["net_profit"] > 0 for t in T) / len(T), 4) if T else 0.0,
                         max_drawdown_pct=eqdd, max_equity_drawdown_pct=eqdd, max_closed_balance_drawdown_pct=round(cdd, 4), mt5_maximal_drawdown_pct=met.get("max_drawdown_pct"),
                         trades=len(T), wins=sum(t["net_profit"] > 0 for t in T), losses=sum(t["net_profit"] < 0 for t in T),
                         sharpe_ratio=met.get("sharpe_ratio"), recovery_factor=met.get("recovery_factor"),
                         commission=round(sum(t["commission"] for t in T), 2), swap=round(sum(t["swap"] for t in T), 2), total_costs=round(sum(t["total_costs"] for t in T), 2),
                         max_win_streak=ws, max_loss_streak=ls, expected_payoff=met.get("expected_payoff"), planned_risk_pct=risk,
                         **{"from": start.isoformat(), "to": last_day, "end_exclusive": end.isoformat()})
            out = CACHE / "products" / slug / "standard"; save(out / f"{period}.trades.json", trades)
            arch = CACHE / "source-runs" / slug / "standard"; arch.mkdir(parents=True, exist_ok=True)
            (arch / f"{period}.htm.gz").write_bytes(rep.read_bytes()); save(arch / f"{period}.meta.json", run)
            fp = dict(slug=slug, mode="standard", expert_sha256=run["ex5_sha256"], settings_sha256=run["set_sha256"], production_native_report_sha256=run["report_sha256"],
                      cached_trades_sha256=sha(out / f"{period}.trades.json"), archived_report_sha256=sha(arch / f"{period}.htm.gz"))
            sym = "USDJPY (Dukascopy real ticks)" if fx else f"Exness {m['canonical']}"
            sizing = ("1x notional (100% of the balance, lots rounded down), no protective stop; R = 1% of the balance" if slug == "noise-area-paper"
                      else f"{risk:g}% risk per trade (lots round up to the broker step)")
            notice = (f"Standalone {sym} native MT5 (Model {run.get('model')}), {start} to {end} exclusive. $10,000 start, {sizing}, 150 ms execution delay, "
                      f"recorded commission and swap. {met.get('history_quality')}. Closed-balance curve; maximum drawdown is the native relative equity drawdown including floating P/L. "
                      f"{m.get('note', NOTE_RAW)}")
            payload = dict(label=m["label"], period=f"{start} to {last_day} (end exclusive {end})", period_key=period, mode="standard", currency="USD", series=series, stats=stats,
                           available_from=start.isoformat(), available_to=last_day, end_exclusive=end.isoformat(), evidence_label=f"Precomputed {NAMES[period]} - research rules",
                           evidence_status="Research evidence", history_quality=met.get("history_quality"), notice=notice, source=SOURCE, source_fingerprint=fp,
                           cached_trade_count=len(trades), trade_coverage_from=trades[0]["open_time"] if trades else None,
                           trade_coverage_to=trades[-1]["close_time"] if trades else None, generated_at=datetime.now(timezone.utc).isoformat(),
                           website_only=True, not_in_active_portfolio=True)
            save(out / f"{period}.json", payload); release.append(dict(slug=slug, period=period, stats=stats, source_fingerprint=fp))
            days = (end - start).days
            print(f"{slug:28s} {period}  n {len(T):4d}  /month {len(T) / days * 30.44:5.1f}  /day {len(T) / days:4.2f}  ret {stats['return_pct']:8.2f}%  "
                  f"PF {stats['profit_factor']}  eqDD {eqdd}", flush=True)
    assert {str(p): sha(p) for p in active} == before, "an active portfolio/installer artifact changed"
    if not release:
        print("LISTINGS: no finished runs yet; nothing written. Missing:", missing, flush=True); return 1
    save(R.OUT / "WEBSITE-RELEASE.json", dict(source=SOURCE, products=release, missing=missing))
    man = json.loads((CACHE / "manifest.json").read_text(encoding="utf-8-sig"))
    man["website_only_research_listings_20261209"] = dict(source=SOURCE, slugs=sorted({r["slug"] for r in release}), native_runs=len(release),
                                                         missing=missing, active_portfolio_changed=False)
    save(CACHE / "manifest.json", man)
    print("LISTINGS DONE", len(release), "cached;", "missing:", missing or "none", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
