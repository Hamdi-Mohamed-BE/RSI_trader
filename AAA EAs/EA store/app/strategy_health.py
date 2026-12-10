"""Strategy health check (owner 2026-12-09, plan C4; process modelled on Matteo Conti's "prop desk" health view).

Question answered for every strategy: are its most recent trades still inside what its own history says is normal?
Method (rules frozen in data/health/HEALTH_RULES.md before the first board was built):
  * ledger = closed trades in R (net result / planned risk), oldest first;
  * baseline = every trade before the last 100 (all trades if that leaves fewer than 100, flagged);
  * 10,000 bootstrap paths per window N in (10, 20, 30, 50, 100) drawn with replacement from the baseline R;
  * for the actual last N trades: return percentile = share of paths with a sum <= the actual sum,
    drawdown percentile = share of paths with a maximum drawdown <= the actual one (drawdown in R from the window start);
  * status from windows N >= 20 only (10 trades is shown, too noisy to judge):
      CRITICAL  drawdown percentile >= 99, or return percentile <= 1, in any window; or 100-trade return percentile <= 2.5
      WARNING   drawdown percentile >= 90, or return percentile <= 10, in any window
      GOOD      otherwise
      NOT ENOUGH DATA when the ledger has fewer than 60 trades.
This is a monitoring screen built on backtest ledgers, not a forecast and not a trading instruction.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

STORE_ROOT = Path(__file__).resolve().parents[1]
HEALTH_ROOT = STORE_ROOT / "data" / "health" / "v1"
WINDOWS = (10, 20, 30, 50, 100)
STATUS_WINDOWS = (20, 30, 50, 100)
PATHS = 10_000
SEED = 20261209
MIN_TRADES = 60
BAND_PCTS = (1, 5, 25, 50, 75, 95, 99)


def max_drawdown(path: np.ndarray) -> np.ndarray:
    """Max drawdown (R, positive) of cumulative paths along the last axis, peak including the 0 start."""
    cum = np.cumsum(path, axis=-1)
    zeros = np.zeros(cum.shape[:-1] + (1,))
    cum0 = np.concatenate([zeros, cum], axis=-1)
    peak = np.maximum.accumulate(cum0, axis=-1)
    return (peak - cum0).max(axis=-1)


def classify(windows: list[dict[str, Any]], trades: int) -> tuple[str, list[str]]:
    if trades < MIN_TRADES:
        return "insufficient", [f"Only {trades} trades in the ledger (need {MIN_TRADES})."]
    crit, warn = [], []
    for w in windows:
        if w["n"] not in STATUS_WINDOWS or w.get("skipped"):
            continue
        n, dd, ret = w["n"], w["dd_pct"], w["ret_pct"]
        if dd >= 99:
            crit.append(f"Last {n} trades: drawdown worse than {dd:.0f}% of simulations.")
        elif dd >= 90:
            warn.append(f"Last {n} trades: drawdown worse than {dd:.0f}% of simulations.")
        if ret <= 1 or (n == 100 and ret <= 2.5):
            crit.append(f"Last {n} trades: return at the {ret:.1f}th percentile.")
        elif ret <= 10:
            warn.append(f"Last {n} trades: return at the {ret:.0f}th percentile.")
    if crit:
        return "critical", crit + warn
    if warn:
        return "warning", warn
    return "good", ["Every window from 20 to 100 trades is inside the normal range of its history."]


def evaluate(r: list[float], seed: int = SEED) -> dict[str, Any]:
    """Health of one ledger (R per trade, oldest first). Deterministic for a given ledger and seed."""
    arr = np.asarray(r, dtype=float)
    n_all = len(arr)
    recent_n = min(100, n_all)
    baseline = arr[: n_all - 100] if n_all - 100 >= 100 else arr
    baseline_overlaps = not (n_all - 100 >= 100)
    rng = np.random.default_rng(seed)
    windows: list[dict[str, Any]] = []
    fan: dict[str, Any] | None = None
    for n in WINDOWS:
        if n_all < n or len(baseline) < 20:
            windows.append({"n": n, "skipped": True})
            continue
        sims = rng.choice(baseline, size=(PATHS, n), replace=True)
        sim_sum = sims.sum(axis=1)
        sim_dd = max_drawdown(sims)
        act = arr[-n:]
        a_sum = float(act.sum())
        a_dd = float(max_drawdown(act[None, :])[0])
        windows.append({
            "n": n,
            "actual_r": round(a_sum, 2),
            "actual_dd_r": round(a_dd, 2),
            "ret_pct": round(100.0 * float((sim_sum <= a_sum).mean()), 1),
            "dd_pct": round(100.0 * float((sim_dd <= a_dd).mean()), 1),
            "expected_r": round(float(np.median(sim_sum)), 2),
            "ret_band": [round(float(x), 2) for x in np.percentile(sim_sum, [5, 95])],
            "dd_p95": round(float(np.percentile(sim_dd, 95)), 2),
            "dd_p99": round(float(np.percentile(sim_dd, 99)), 2),
        })
        if n == recent_n or (n == 100):
            cum = np.cumsum(sims, axis=1)
            fan = {"n": n, "actual": [0.0] + [round(float(x), 3) for x in np.cumsum(act)],
                   "bands": {str(p): [0.0] + [round(float(x), 3) for x in np.percentile(cum, p, axis=0)] for p in BAND_PCTS}}
    if fan is None and n_all >= 10 and len(baseline) >= 20:
        n = min(n_all, 100)
        sims = rng.choice(baseline, size=(PATHS, n), replace=True)
        cum = np.cumsum(sims, axis=1)
        fan = {"n": n, "actual": [0.0] + [round(float(x), 3) for x in np.cumsum(arr[-n:])],
               "bands": {str(p): [0.0] + [round(float(x), 3) for x in np.percentile(cum, p, axis=0)] for p in BAND_PCTS}}
    status, reasons = classify(windows, n_all)
    cum_all = np.concatenate([[0.0], np.cumsum(arr)]) if n_all else np.array([0.0])
    peak = np.maximum.accumulate(cum_all)
    wins = arr[arr > 0].sum()
    losses = -arr[arr < 0].sum()
    last = arr[-recent_n:] if n_all else arr
    return {
        "status": status,
        "reasons": reasons,
        "trades": n_all,
        "baseline_trades": int(len(baseline)),
        "baseline_overlaps_recent": baseline_overlaps,
        "recent_trades": int(recent_n),
        "total_r": round(float(arr.sum()), 2),
        "avg_r": round(float(arr.mean()), 4) if n_all else None,
        "baseline_avg_r": round(float(baseline.mean()), 4) if len(baseline) else None,
        "recent_avg_r": round(float(last.mean()), 4) if len(last) else None,
        "profit_factor": round(float(wins / losses), 3) if losses > 0 else None,
        "win_rate_pct": round(100.0 * float((arr > 0).mean()), 1) if n_all else None,
        "max_dd_r": round(float((peak - cum_all).max()), 2),
        "current_dd_r": round(float(peak[-1] - cum_all[-1]), 2),
        "windows": windows,
        "fan": fan,
        "equity": [round(float(x), 3) for x in cum_all],
    }


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_board() -> dict[str, Any] | None:
    path = HEALTH_ROOT / "board.json"
    if not path.is_file():
        return None
    return _load(str(path), path.stat().st_mtime)


def load_detail(slug: str) -> dict[str, Any] | None:
    if not slug.replace("-", "").replace("_", "").isalnum():
        return None
    path = HEALTH_ROOT / "detail" / f"{slug}.json"
    if not path.is_file():
        return None
    return _load(str(path), path.stat().st_mtime)
