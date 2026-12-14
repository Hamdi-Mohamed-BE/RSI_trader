"""FTMO simulation of every strategy in GOOD health (owner 2026-12-09: "simulate ftmo on all the good health EAs").

Streams come from the Strategy Health ledgers (EA store data/health/v1): each strategy's native MT5 trade list in R
(website 5y evidence cache or the study's native run) plus the verified 2026-08-01 -> today sync, rescaled to the ledger's R units
exactly as tools/build_health.py does. Engine = frozen copy of Multi Firm Funded 2026-11-17/sim_crb.py (sim.py, sha 3f64291ad4a11e24),
only fed a different INPUTS file through VARIANT. Closed trades only (the health ledgers have no intratrade marks), so daily-loss and
max-loss checks use closed balance: OPTIMISTIC versus the mark-based Best 1-Step studies. The control B1S is the Best 1-Step roster
built the same way, so GOOD vs B1S is like for like.

Run:  python make_inputs.py
      VARIANT=_GOOD python sim.py days && VARIANT=_GOOD python sim.py run      (same for _B1S, _GOODNN)
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

H = Path(__file__).resolve().parent
HEALTH = H.parents[1] / "EA store" / "data" / "health" / "v1"
WINDOW = (date(2021, 12, 9), date(2026, 11, 28))  # common span: research ledgers end 2026-11-28; product caches start 2021-11
# News Pulse XAG is Good but excluded: news straddles, 5-minute news rules at FTMO, and the tester's release-spike fills
# (2026-12-09 Dukascopy rebuild: entry slippage 1.3R per trade) make its ledger unusable for a prop simulation.
EXCLUDE = {"news-pulse-xag": "news straddle; tester release fills not realistic (XAU News Rebuild Raw 2026-12-09)"}
B1S = ["nasdaq-5m-candle-momentum", "usdjpy-london-open-momentum", "3-way-gold", "ema3", "us100-selective-orb-v3", "xau-rsi-vwap",
       "orb-volume-profile-volume-confirmed", "overnight-bias-orb", "asia-breakout", "gold-breakout-ql-a", "morning-momentum",
       "usdjpy-gotobi", "nasdaq-efficiency-breakout"]  # BEST1STEP-20261208D minus Relative Strength (funded-only by owner decision)


def last_sunday(y, m):
    d = (date(y, m + 1, 1) if m < 12 else date(y + 1, 1, 1)) - timedelta(days=1)
    while d.weekday() != 6:
        d -= timedelta(days=1)
    return datetime.combine(d, time(1), timezone.utc).timestamp()


def prague_midnight(d):
    s = datetime.combine(d, time(0), timezone.utc).timestamp()
    return s - (7200 if last_sunday(d.year, 3) <= s - 7200 < last_sunday(d.year, 10) else 3600)


def epoch(s: str) -> float:
    return datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp()


def trades(slug: str) -> list[dict]:
    base = json.loads((HEALTH / "ledger" / f"{slug}.json").read_text(encoding="utf-8"))["trades"]
    sync_p = HEALTH / "sync" / f"{slug}.json"
    if sync_p.is_file():
        s = json.loads(sync_p.read_text(encoding="utf-8"))
        scale = (s.get("overlap") or {}).get("r_scale") or 1.0
        last = base[-1]["close"] if base else ""
        base = base + [dict(t, r=t["r"] / scale) for t in s["trades"] if t["close"] > last]
    return base


def build(name: str, slugs: list[str], board: dict) -> dict:
    t0, t1 = prague_midnight(WINDOW[0]), prague_midnight(WINDOW[1])
    cand, per = [], {}
    for slug in slugs:
        n = 0
        for i, t in enumerate(trades(slug)):
            op, cl = epoch(t["open"]), epoch(t["close"])
            if op < t0 or cl >= t1:
                continue
            cand.append(dict(id=f"{slug}|{i}", ea=slug, op=op, cl=cl, side=t["side"], unit_risk=1.0, entry_unit_cost=0.0,
                             unit_gross=float(t["r"]), unit_commission=0.0, unit_swap=0.0, marks=[]))
            n += 1
        per[slug] = dict(trades=n, r=round(sum(c["unit_gross"] for c in cand if c["ea"] == slug), 2), status=board.get(slug))
    cand.sort(key=lambda c: (c["cl"], c["op"]))
    out = dict(name=name, year_begin_epoch=t0, year_end_exclusive_epoch=t1, window=[WINDOW[0].isoformat(), WINDOW[1].isoformat()],
               marks="none: closed trades only (optimistic daily / max loss)", members=per, candidates=cand)
    (H / f"INPUTS_{name}.json").write_text(json.dumps(out), encoding="utf-8")
    months = (WINDOW[1] - WINDOW[0]).days / 30.4375
    print(f"{name}: {len(slugs)} EAs, {len(cand)} trades ({len(cand) / months:.1f}/month, {len(cand) / ((WINDOW[1] - WINDOW[0]).days):.2f}/day), "
          f"{sum(c['unit_gross'] for c in cand):.1f}R")
    return per


def main() -> None:
    rows = json.loads((HEALTH / "board.json").read_text(encoding="utf-8"))["strategies"]
    board = {r["slug"]: r["status"] for r in rows}
    good = [r["slug"] for r in rows if r["status"] == "good" and r["slug"] not in EXCLUDE]
    info = dict(board_generated_at=json.loads((HEALTH / "board.json").read_text(encoding="utf-8"))["generated_at"], excluded=EXCLUDE,
                good=build("GOOD", good, board), b1s=build("B1S", B1S, board),
                good_b1s=build("GOODB1S", [s for s in B1S if board.get(s) == "good"], board))
    (H / "MEMBERS.json").write_text(json.dumps(info, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
