"""Build the Strategy Health board (data/health/v1/board.json + detail/<slug>.json).

Ledgers (R per closed trade, oldest first):
  * website products: the bound 5-year evidence cache of the product's recommended mode (estimated_r), then
    any newer trades from data/health/v1/sync/<slug>.json (fresh native runs, tools/health_sync.py);
  * research strategies not on the website before 2026-12-09: the study's own long native MT5 run (RESEARCH below),
    R = net / (risk % x balance before the trade), then the same sync overlay.
Never invents trades: a strategy without a ledger is listed as "no ledger".
Run from AAA EAs/EA store:  uv run python tools/build_health.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.strategy_health import HEALTH_ROOT, PATHS, SEED, WINDOWS, evaluate  # noqa: E402

PKG = ROOT.parent / "BM Trading Robust Sets 2026-08-04"
CACHE = ROOT / "data/evidence-cache/v1/products"
BEST1STEP = {"nasdaq-5m-candle-momentum", "usdjpy-london-open-momentum", "3-way-gold", "ema3", "us100-selective-orb-v3", "xau-rsi-vwap",
             "orb-volume-profile-volume-confirmed", "overnight-bias-orb", "asia-breakout", "gold-breakout-ql-a", "morning-momentum",
             "usdjpy-gotobi", "nasdaq-efficiency-breakout", "relative-strength"}
NO_STOP_NOTE = "No protective stop in the rules: R here = net result / 1% of the balance before the trade."

# key: (label, symbol, timeframe, study folder / native case, risk % per trade, strategy family, note)
RESEARCH = {
    "usdjpy-gotobi": ("USDJPY Gotobi", "USDJPY", "M1", "USDJPY Gotobi PLB Raw 2026-12-08/native/nw-USDJPY.duka-G_MAIN-all", 0.5, "Calendar (Japanese settlement days)",
                      "Dukascopy real ticks 2016-2026 (custom symbol USDJPY.duka)."),
    "gold-breakout-ql-a": ("Gold Breakout QL A", "XAUUSD", "M30", "Gold Breakout QL Optimization 2026-12-03/native/nw-XAUUSD-PICK-all", 1.0, "Channel breakout, long only",
                           "Optimised version A (v1.10 native run); the profile runs v1.21 with the same signals."),
    "morning-momentum": ("Morning Momentum", "USTEC", "M10", "Twin Continuation Raw 2026-12-04/native/nw-USTEC-MOM-all", 1.0, "Opening momentum", ""),
    "relative-strength": ("Relative Strength", "USTEC", "M1", "Relative Strength Raw 2026-12-05/native/nw-USTEC-MAIN-all", 1.0, "Nasdaq vs S&P 500 relative strength", ""),
    "nasdaq-efficiency-breakout": ("Nasdaq Efficiency Breakout", "USTEC", "M5", "Viewer Nasdaq Day Trade Raw 2026-12-08/native/nw-USTEC-EXIT-all", 1.0, "Efficiency-ratio breakout", ""),
    "noise-band-wide": ("Noise Band WIDE", "USTEC", "M30", "Noise Band Raw 2026-11-11/native/nw-USTEC-WIDE-all", 1.0, "Intraday noise-band breakout", ""),
    "noise-area-paper": ("Noise Area (paper rules)", "USTEC", "M30", "Noise Area Paper Raw 2026-12-04/native/nw-USTEC-PAPER-all", 1.0, "Intraday noise-area momentum", NO_STOP_NOTE),
    "uk100-monday-dip": ("UK100 Monday Dip", "UK100", "H1", "FTSE Three Setup Raw 2026-10-27/native/nw-UK100-S2-max", 0.75, "Monday mean reversion", ""),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def iso(value: str) -> str:
    return str(value).replace(" ", "T")[:19]


def research_trades(case: str, risk_pct: float) -> tuple[list[dict], dict]:
    folder = PKG / case
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert run.get("ok") and not run.get("input_mismatches"), case
    rows = sorted(json.loads(gzip.open(folder / "trades.json.gz").read()), key=lambda t: (t["close_time"], t["open_time"]))
    balance = float(run["metrics"]["initial_balance"] if isinstance(run.get("metrics"), dict) else 10_000.0)
    out = []
    for t in rows:
        risk = risk_pct / 100.0 * balance
        out.append({"open": iso(t["open_time"]), "close": iso(t["close_time"]), "side": t.get("side"), "r": round(t["net_profit"] / risk, 4)})
        balance += t["net_profit"]
    meta = {"source": f"Native MT5 run {run['case']} ({run['start']} to {run['end_exclusive']} exclusive), {run['metrics'].get('history_quality')}",
            "report_sha256": run.get("report_sha256"), "data_end": run["end_exclusive"].replace(".", "-")}
    return out, meta


def product_trades(product) -> tuple[list[dict], dict] | None:
    from tools.precompute_evidence_cache import recommended_mode
    mode = recommended_mode(product)
    path = CACHE / product.slug / mode / "5y.trades.json"
    summary = CACHE / product.slug / mode / "5y.json"
    if not path.is_file() or not summary.is_file():
        return None
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = rows.get("trades", rows) if isinstance(rows, dict) else rows
    rows = [t for t in rows if t.get("estimated_r") is not None]
    if not rows:
        return None
    rows.sort(key=lambda t: (str(t["close_time"]), str(t["open_time"])))
    s = json.loads(summary.read_text(encoding="utf-8-sig"))
    out = [{"open": iso(t["open_time"]), "close": iso(t["close_time"]), "side": t.get("side"), "r": round(float(t["estimated_r"]), 4)} for t in rows]
    meta = {"source": f"Website 5-year native evidence cache ({mode} mode, {s['period']})", "trades_sha256": sha(path), "data_end": s["available_to"], "mode": mode}
    return out, meta


def overlay(key: str, trades: list[dict], meta: dict) -> tuple[list[dict], dict]:
    path = HEALTH_ROOT / "sync" / f"{key}.json"
    if not path.is_file():
        return trades, meta
    sync = json.loads(path.read_text(encoding="utf-8"))
    last_close = trades[-1]["close"] if trades else ""
    scale = (sync.get("overlap") or {}).get("r_scale") or 1.0  # same trades, R units of the old ledger (fresh $10k runs can round lots up)
    new = [dict(t, r=round(t["r"] / scale, 4)) for t in sync["trades"] if t["close"] > last_close]
    meta = dict(meta, sync_source=sync["source"], sync_new_trades=len(new), sync_overlap=sync.get("overlap"), sync_r_rescaled_by=round(1 / scale, 4),
                data_end=max(meta["data_end"], sync["data_end"]))
    return trades + new, meta


def main() -> int:
    from app.catalog import get_website_catalog
    entries = []
    listed = {p.slug for p in get_website_catalog()}
    for p in get_website_catalog():
        if p.slug in RESEARCH:  # 2026-12-09 research listings: keep the study's longer native ledger (added below)
            continue
        got = product_trades(p)
        entries.append(dict(slug=p.slug, label=p.label, symbol=p.canonical, timeframe=p.timeframe, family=p.strategy, website=True,
                            research_only=bool(p.website_only), note="", got=got))
    for key, (label, sym, tf, case, risk, family, note) in RESEARCH.items():
        entries.append(dict(slug=key, label=label, symbol=sym, timeframe=tf, family=family, website=key in listed, research_only=True, note=note,
                            got=research_trades(case, risk)))
    board, now = [], datetime.now(timezone.utc).isoformat()
    for e in entries:
        got = e.pop("got")
        row = dict(e, in_best_1step=e["slug"] in BEST1STEP)
        if got is None:
            board.append(dict(row, status="no-ledger", reasons=["No per-trade R ledger (no stop-defined trades in the cache)."]))
            continue
        save(HEALTH_ROOT / "ledger" / f"{e['slug']}.json", {"meta": got[1], "trades": got[0]})
        trades, meta = overlay(e["slug"], *got)
        h = evaluate([t["r"] for t in trades])
        last = trades[-1] if trades else None
        span_days = max(1.0, (datetime.fromisoformat(trades[-1]["close"]) - datetime.fromisoformat(trades[0]["open"])).days) if trades else 1.0
        row.update(status=h["status"], reasons=h["reasons"], meta=meta, last_trade=last["close"] if last else None,
                   first_trade=trades[0]["open"] if trades else None, trades_per_month=round(len(trades) / span_days * 30.44, 2),
                   trades_per_day=round(len(trades) / span_days, 3),
                   **{k: h[k] for k in ("trades", "total_r", "avg_r", "recent_avg_r", "baseline_avg_r", "profit_factor", "win_rate_pct", "max_dd_r",
                                        "current_dd_r", "baseline_trades", "baseline_overlaps_recent")})
        row["windows"] = [{k: w[k] for k in ("n", "actual_r", "ret_pct", "dd_pct", "actual_dd_r") if k in w} | ({"skipped": True} if w.get("skipped") else {}) for w in h["windows"]]
        board.append(row)
        save(HEALTH_ROOT / "detail" / f"{e['slug']}.json", dict(row, windows=h["windows"], fan=h["fan"], equity=h["equity"],
                                                                 recent=trades[-100:], generated_at=now))
    order = {"good": 0, "warning": 1, "critical": 2, "insufficient": 3, "no-ledger": 4}
    board.sort(key=lambda r: (order[r["status"]], -(r.get("recent_avg_r") or -9)))
    counts = {k: sum(r["status"] == k for r in board) for k in order}
    save(HEALTH_ROOT / "board.json", dict(generated_at=now, method=dict(windows=list(WINDOWS), paths=PATHS, seed=SEED,
                                                                         rules="data/health/HEALTH_RULES.md"),
                                          counts=counts, strategies=board))
    for r in board:
        print(f"{r['status']:12} {r['label'][:38]:38} n={r.get('trades', '-'):>5} last100 avgR={r.get('recent_avg_r')} end={(r.get('meta') or {}).get('data_end')}")
    print("COUNTS", counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
