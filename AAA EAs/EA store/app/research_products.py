"""Research listings added 2026-11-10 (owner: "add the new EAs to the website"): Overnight Bias ORB, Vault Break (US100, video ideas) and Gold Band Wave (XAUUSD).
Website only: not sellable, not an installer item and not a website portfolio member. Figures come only from the bound evidence cache written by
BM Trading Robust Sets 2026-08-04/Merge 1Step 60d Search 2026-11-10/build_web.py (standalone native MT5 runs); a missing cache period is never invented."""
from __future__ import annotations

from .catalog import Evidence, LogicStep, PACKAGE_ROOT, Product, STORE_ROOT

PERIODS = ("6m", "1y", "3y", "5y")
BEST1STEP = {"overnight-bias-orb", "usdjpy-gotobi", "gold-breakout-ql-a", "morning-momentum", "relative-strength", "nasdaq-efficiency-breakout"}
NOTE = "Research only. Raw rules, not optimised; the raw test used 2019-2023 as development and the rest as out-of-sample. Not for sale."
EAS = {
    "overnight-bias-orb": dict(
        label="Overnight Bias ORB", canonical="USTEC", timeframe="M15", period=15, category="Indices", asset_group="indices", accent="blue",
        strategy="Opening-range breakout with an overnight bias",
        tagline="Trades the 09:30 New York range break only in the direction the overnight range points to.",
        description=("Overnight Bias ORB measures the overnight range (00:00-09:30 New York). If the 09:30 open is in its top third the day is long-only, in its bottom third "
                     "short-only, in the middle third no trade. The first M15 close beyond the 09:30-09:45 range in the bias direction enters, when ADX(14) is above 20. "
                     "Raw rules from a recorded interview, tested on Exness USTEC 2019-07 to 2026-11 (all years +117.5R, PF 1.35, equity DD 10.7%)."),
        session="New York 10:00-15:15 entries, flat 15:30", exit_mode="Stop 0.3 x 15-day average daily range, target 3x the stop, flat 15:30 NY",
        logic=[("Overnight range", "High and low of 00:00-09:30 New York on M15 bars."),
               ("Bias", "09:30 open in the top third: long only; bottom third: short only; middle: no trade that day."),
               ("Entry", "First M15 close above / below the 09:30-09:45 bar in the bias direction, ADX(14) > 20, until 15:15. One trade a day."),
               ("Exit", "Stop 0.3 x the 15-day average true daily range, target 3x that distance, close everything at 15:30 New York.")],
        source="Video ORB VWAP Ideas Raw 2026-11-09/EA/Video Ideas Raw EA.ex5", set_source="Video ORB VWAP Ideas Raw 2026-11-09/PLAN.md (InpStrategy 4)"),
    "vault-break": dict(
        label="Vault Break", canonical="USTEC", timeframe="M30", period=30, category="Indices", asset_group="indices", accent="blue",
        strategy="Session barrier breakout, long only",
        tagline="High win-rate US100 longs above a barrier set from the 01:00 New York open and above VWAP.",
        description=("Vault Break takes the M30 open at 01:00 New York (midnight Central Time) and sets a barrier 30% of the 15-session ATR above it. "
                     "An M30 close above both the barrier and the session VWAP between 11:00 and 15:00 buys, up to three trades a day, one at a time. "
                     "Target 40 points, stop 75 points, flat at 15:30. Raw rules from a recorded interview; the owner approved it for its high win rate although it "
                     "failed the raw gate (all years PF 1.06; Monte Carlo check failed)."),
        session="New York 11:00-15:00 entries, flat 15:30", exit_mode="Target 40 points, stop 75 points, flat 15:30 NY",
        logic=[("Barrier", "M30 open at 01:00 New York + 30% of the 15-session ATR; VWAP anchored at 01:00."),
               ("Entry", "M30 close above the barrier and the VWAP on a bar closing 11:00-15:00; buy at the next open. Up to 3 trades a day, one at a time."),
               ("Exit", "Target 40 points, stop 75 points, close everything at 15:30 New York.")],
        source="Video ORB VWAP Ideas Raw 2026-11-09/EA/Video Ideas Raw EA.ex5", set_source="Video ORB VWAP Ideas Raw 2026-11-09/PLAN.md (InpStrategy 2)"),
    "gold-band-wave": dict(
        label="Gold Band Wave", canonical="XAUUSD", timeframe="H4", period=240, category="Gold", asset_group="metals", accent="gold",
        strategy="Bollinger-band trend wave",
        tagline="Follows gold trends when the BBTrend wave crosses its signal line in the direction of the SMA200.",
        description=("BBTrend compares the distance between two Bollinger bands (20 and 50 bars, 2 deviations). A cross of BBTrend over its SMA9 signal opens a trade "
                     "when the close is on the same side of the SMA200; the opposite cross exits and can reverse. Stop 2 x ATR(14), no fixed target. "
                     "Raw rules from a pasted clip; all years +44.3R, PF 1.22, equity DD 19.3%; development 2019-23 flat, gains in 2024-26."),
        session="All day, H4 bars", exit_mode="Stop 2 x ATR(14); exit / reverse on the opposite cross; no target",
        logic=[("Wave", "BBTrend = (|lower20 - lower50| - |upper20 - upper50|) / middle20 x 100 on H4."),
               ("Signal", "SMA(9) of BBTrend. A cross up is a buy signal, a cross down a sell signal."),
               ("Trend filter", "Buy only above the SMA200, sell only below it."),
               ("Exit", "Stop 2 x ATR(14); close (and possibly reverse) on the opposite cross.")],
        source="Gold Band Wave Raw 2026-11-10/EA/Gold Band Wave Raw EA.ex5", set_source="Gold Band Wave Raw 2026-11-10/PLAN.md"),
}


# 2026-12-09 (owner: "add all new strategies"): strategies researched after 2026-11-10. Caches from tools/build_research_listings.py
# (standalone native MT5 period runs of tools/research_listing_runs.py). A listing appears only when its bound 1y cache exists.
NOTE_RAW = "Research only. Raw rules from the study, not optimised. Not for sale."
EAS_20261209 = {
    "usdjpy-gotobi": dict(
        label="USDJPY Gotobi", canonical="USDJPY", timeframe="M1", period=1, category="Forex", asset_group="forex", accent="blue",
        strategy="Calendar effect on Japanese settlement days",
        tagline="Sells USDJPY before the Tokyo fixing on Gotobi days, when importers buy dollars, and is out 35 minutes later.",
        description=("On Gotobi days (the 5th, 10th, 15th, 20th, 25th and month end, moved for weekends and Japanese holidays) Japanese companies settle dollar "
                     "payments around the 09:55 Tokyo fixing. The EA sells USDJPY at 00:55 UTC with a 12-pip stop and closes at 01:30 UTC. "
                     "Tested on Dukascopy real ticks 2016-2026: every year positive, 10,000 random calendars never matched it."),
        session="Gotobi days only, 00:55-01:30 UTC", exit_mode="Stop 12 pips; time exit 01:30 UTC; no target",
        logic=[("Calendar", "Gotobi days from a fixed table (5th, 10th, 15th, 20th, 25th, month end; moved for weekends and Japanese holidays) to 2027-12-30."),
               ("Entry", "Sell at 00:55 UTC (09:55 Tokyo, five minutes before the fixing). Skipped if the spread is wider than the stop."),
               ("Exit", "Stop 12 pips above entry; otherwise close at 01:30 UTC. Fridays, 24 and 31 December are flat by 16:30 New York.")],
        source="USDJPY Gotobi PLB Raw 2026-12-08/EA/USDJPY Gotobi PLB Research EA.ex5", set_source="USDJPY Gotobi PLB Raw 2026-12-08/RULES.md (GOTOBI MAIN)",
        risk_note="Standalone $10,000 native MT5 tests at 0.5% risk per trade (the study's setting); lots round up to the broker step.",
        history="Dukascopy real ticks (custom symbol USDJPY.duka), data to 2026-12-04. Live spreads at 00:55 UTC can differ."),
    "gold-breakout-ql-a": dict(
        label="Gold Breakout QL A", canonical="XAUUSD", timeframe="M30", period=30, category="Gold", asset_group="metals", accent="gold",
        strategy="Channel breakout with a daily trend filter, long only",
        tagline="Buys gold on a break of its 150-hour high when the daily trend is up, with a 2.5 ATR trailing stop.",
        description=("A buy stop sits at the highest high of the last 150 hours when gold is above its level of 144 hours ago and above the daily SMA20. "
                     "Stop 5 x ATR, trailing 2.5 x ATR from the start, target 2.5R, at most three trades a day, orders 01:00-20:00 UTC and flat at 20:45 UTC. "
                     "Version A of the pipeline optimisation (walk-forward failed; disclosed)."),
        session="Orders 01:00-20:00 UTC, flat 20:45 UTC", exit_mode="Stop 5 ATR, trailing 2.5 ATR, target 2.5R, flat 20:45 UTC",
        logic=[("Direction", "Long only, when close > close 144 hours ago and > the daily SMA20."),
               ("Entry", "Buy stop at the 150-hour high, re-priced each M30 bar; up to 3 entries a day."),
               ("Exit", "Initial stop 5 x ATR(14), trailing stop 2.5 x ATR immediately, target 2.5R, everything flat at 20:45 UTC.")],
        source="Gold Breakout QL Optimization 2026-12-03/EA/Gold Breakout QL v110.ex5", set_source="Gold Breakout QL Optimization 2026-12-03/FINAL.json (pick A)",
        note="Research only. Optimised (version A); validation passed but walk-forward failed. The Best 1-Step profile runs v1.21 with the same signals. Not for sale."),
    "morning-momentum": dict(
        label="Morning Momentum", canonical="USTEC", timeframe="M10", period=10, category="Indices", asset_group="indices", accent="blue",
        strategy="Opening momentum, Nasdaq",
        tagline="Joins strong Nasdaq morning momentum when a 10-minute oscillator crosses +/-100 after the cash open.",
        description=("Between 08:40 and 09:30 Chicago time a 10-minute momentum oscillator crossing +100 buys and crossing -100 sells. "
                     "Stop 75 points, no target, closed at 14:50 Chicago time. Raw rules from Matteo Conti's strategy sheet (Twin Continuation, morning part)."),
        session="Entries 08:40-09:30 CT, flat 14:50 CT", exit_mode="Stop 75 points; time exit 14:50 CT; no target",
        logic=[("Signal", "M10 oscillator crosses +100 (buy) or -100 (sell) between 08:40 and 09:30 Chicago time."),
               ("Exit", "Stop 75 points; otherwise close at 14:50 Chicago time. One position at a time.")],
        source="Twin Continuation Raw 2026-12-04/EA/Twin Continuation Research EA.ex5", set_source="Twin Continuation Raw 2026-12-04/RULES.md (MOM)"),
    "relative-strength": dict(
        label="Relative Strength", canonical="USTEC", timeframe="M1", period=1, category="Indices", asset_group="indices", accent="blue",
        strategy="Nasdaq versus S&P 500 relative strength",
        tagline="At 10:00 New York, trades the Nasdaq in the direction it is out- or under-performing the S&P 500 beyond 1.25 sigma.",
        description=("At 10:00 New York the Nasdaq move since 09:29 is compared with beta x the S&P 500 move, scaled by the 20-day residual sigma. "
                     "Z >= 1.25 buys, Z <= -1.25 sells. Stop 0.6 and target 1.0 x the 20-day average regular-session range; flat at 15:58 New York. "
                     "Raw rules from Matteo Conti's strategy sheet."),
        session="Decision 10:00 NY, flat 15:58 NY", exit_mode="Stop 0.6 x / target 1.0 x the 20-day average range; flat 15:58 NY",
        logic=[("Signal", "Z = (ln Nasdaq move - beta x ln S&P move) / (20-day residual sigma x sqrt 30) at 10:00 New York."),
               ("Entry", "Z >= 1.25 buy, Z <= -1.25 sell, one trade a day."),
               ("Exit", "Stop 0.6 x and target 1.0 x the 20-day average RTH range; close at 15:58 New York.")],
        source="Relative Strength Raw 2026-12-05/EA/Relative Strength Research EA.ex5", set_source="Relative Strength Raw 2026-12-05/RULES.md (MAIN)"),
    "nasdaq-efficiency-breakout": dict(
        label="Nasdaq Efficiency Breakout", canonical="USTEC", timeframe="M5", period=5, category="Indices", asset_group="indices", accent="blue",
        strategy="Efficiency-ratio breakout inside the noise band",
        tagline="Breakouts above an 8-bar high only when the move is efficient (ER > 0.40) and outside the day's noise band.",
        description=("Long when the M5 close is above a rising SMA16, above the previous 8 highs, the 20-bar Kaufman efficiency ratio is above 0.40 and price is "
                     "above the 14-day noise band (mirror for shorts). Signals 09:40-15:00 New York, stop 2 x ATR, no trailing stop, flat at 15:55. "
                     "Rules from an Algovibes viewer video (the video's better 'stop + 15:55 exit' version)."),
        session="Signals 09:40-15:00 NY, flat 15:55 NY", exit_mode="Stop 2 x ATR(14); flat 15:55 NY; no target",
        logic=[("Trend", "Close above a rising SMA(16) (below a falling one for shorts)."),
               ("Breakout", "Close beyond the previous 8 bars' extreme, efficiency ratio(20) > 0.40, and outside the 14-day noise band."),
               ("Exit", "Stop 2 x ATR(14) from entry; everything flat at 15:55 New York.")],
        source="Viewer Nasdaq Day Trade Raw 2026-12-08/EA/Viewer Nasdaq Day Trade Research EA.ex5", set_source="Viewer Nasdaq Day Trade Raw 2026-12-08/RULES.md (EXIT)"),
    "noise-band-wide": dict(
        label="Noise Band WIDE", canonical="USTEC", timeframe="M30", period=30, category="Indices", asset_group="indices", accent="blue",
        strategy="Intraday noise-band momentum",
        tagline="Follows the Nasdaq once it moves more than 1.4 x sqrt(time) x ATR away from the 09:30 open.",
        description=("Every 30 minutes from 10:00 to 15:00 New York the move since the 09:30 open is compared with 1.4 x sqrt(half-hours) x ATR(14). "
                     "A close beyond it enters at the next open; stop 2 x ATR, trailing 2 x ATR once +1R, flat at 15:55. One trade a day. "
                     "QuantLab's simplified version of the Zarattini / Aziz / Barbon noise band."),
        session="Checks 10:00-15:00 NY, flat 15:55 NY", exit_mode="Stop 2 ATR, trailing 2 ATR after +1R, flat 15:55 NY",
        logic=[("Band", "threshold = 1.4 x sqrt(K) x ATR(14) on M30, K = half-hours since 09:30 New York."),
               ("Entry", "Closed M30 bar beyond open +/- threshold; enter at the next open; first signal of the day only."),
               ("Exit", "Stop 2 x ATR; trailing 2 x ATR once the trade is +1R; flat at 15:55 New York.")],
        source="Noise Band Raw 2026-11-11/EA/Noise Band Research EA.ex5", set_source="Noise Band Raw 2026-11-11/RULES.md (WIDE)"),
    "noise-area-paper": dict(
        label="Noise Area (paper rules)", canonical="USTEC", timeframe="M1", period=1, category="Indices", asset_group="indices", accent="blue",
        strategy="Intraday noise-area momentum with a VWAP trail",
        tagline="The 'Beat the Market' paper rules on the Nasdaq: trade outside the noise area, trail on VWAP, flat by the close.",
        description=("The noise area is max/min(09:30 open, prior close) +/- the 14-day average move from the open at that time of day. At every HH:00 and HH:30 from "
                     "10:00 to 15:30 New York the EA goes long above max(upper, VWAP), short below min(lower, VWAP), and reverses or exits when price "
                     "crosses back. No fixed stop; 1x notional; flat at 15:55. Zarattini, Aziz and Barbon (2024)."),
        session="Checks HH:00 / HH:30, 10:00-15:30 NY, flat 15:55 NY", exit_mode="Trail on max/min(band, VWAP); reversal; flat 15:55 NY; no fixed stop",
        logic=[("Noise area", "Upper = max(open, prior close) x (1 + sigma), lower = min(...) x (1 - sigma), sigma = 14-day mean |move from open| at that time."),
               ("Entry", "Long above max(upper, VWAP); short below min(lower, VWAP), checked every half hour 10:00-15:30 New York."),
               ("Exit", "Close or reverse when price crosses back through the trail; everything flat at 15:55 New York.")],
        source="Noise Area Paper Raw 2026-12-04/EA/Noise Area Paper Research EA.ex5", set_source="Noise Area Paper Raw 2026-12-04/RULES.md (PAPER)",
        risk_note="Standalone $10,000 native MT5 tests at 1x notional (100% of the balance per trade, lots rounded down); no protective stop."),
    "uk100-monday-dip": dict(
        label="UK100 Monday Dip", canonical="UK100", timeframe="H1", period=60, category="Indices", asset_group="indices", accent="blue",
        strategy="Monday mean reversion, FTSE 100",
        tagline="Buys the FTSE 100 once on a London Monday when it is below its 20-hour average and RSI is under 40.",
        description=("On a London Monday the first closed H1 bar below its SMA(20) with RSI(14) < 40 buys at the next open. Stop 2.5 x ATR(14), target 2R, "
                     "time exit after 24 hours. Setup 2 of a pasted 'UK 100 bot' clip; the only one of its three setups that passed our raw test."),
        session="London Mondays, H1", exit_mode="Stop 2.5 ATR, target 2R, time exit after 24 h",
        logic=[("Signal", "London-calendar Monday, close < SMA(20), RSI(14) < 40; at most one entry per Monday."),
               ("Exit", "Stop 2.5 x ATR(14), target 5 x ATR (2R), close after 24 hours at the latest.")],
        source="FTSE Three Setup Raw 2026-10-27/EA/FTSE Three Setup Research EA.ex5", set_source="FTSE Three Setup Raw 2026-10-27/RULES.md (S2)",
        risk_note="Standalone $10,000 native MT5 tests at 0.75% risk per trade (the study's setting); lots round up to the broker step."),
}
EAS.update({k: dict(v, note=v.get("note", NOTE_RAW), added="20261209") for k, v in EAS_20261209.items()})


def website_products() -> list[Product]:
    from .evidence_cache import load_product_summary
    out = []
    for slug, m in EAS.items():
        periods = tuple(p for p in PERIODS if (STORE_ROOT / "data/evidence-cache/v1/products" / slug / "standard" / f"{p}.json").is_file())
        if "1y" not in periods:
            continue  # never invent performance if the bound cache is missing
        payload = load_product_summary(slug, "standard", "1y")
        if payload is None:
            continue
        s = payload["stats"]
        ev = Evidence(label=payload["evidence_label"], period=payload["period"], return_pct=s["return_pct"], profit_factor=s["profit_factor"], drawdown_pct=s["max_drawdown_pct"],
                      win_rate_pct=s["win_rate_pct"], trades=s["trades"], sharpe_ratio=s.get("sharpe_ratio"), max_win_streak=s.get("max_win_streak"), max_loss_streak=s.get("max_loss_streak"),
                      recovery_factor=s.get("recovery_factor"), history_quality=payload["history_quality"], source_note=payload["notice"], status="Research evidence", caution=m.get("note", NOTE))
        out.append(Product(
            label=m["label"], installer_label=m["label"], slug=slug, canonical=m["canonical"], timeframe=m["timeframe"], period_minutes=m["period"],
            expert=m["source"].split("/")[-1], expert_source=m["source"], set_source=m["set_source"], category=m["category"], asset_group=m["asset_group"],
            strategy=m["strategy"], tagline=m["tagline"], description=m["description"], session=m["session"], exit_mode=m["exit_mode"],
            deployment_session=("Research listing; also in the Best 1-Step profile" if slug in BEST1STEP else "Research listing (not in the website portfolios)"), risk_note=m.get("risk_note", "Standalone $10,000 native MT5 tests at 1% risk per trade; lots round up to the broker step."),
            logic_audit="Source-code verified", logic_audit_note="Rules are the frozen raw research EA; see the study folder named in the source path.",
            logic=[LogicStep(title=t, detail=d) for t, d in m["logic"]],
            limitations=[m.get("note", NOTE), m.get("history", "Exness broker history; earlier ticks are generated (real ticks from 2026-01-01). Live spreads and fills can differ."),
                         "Each period is a separate $10,000 run, not a combined portfolio or a forecast."],
            price=0, accent=m["accent"], website_only=True, research_note=m.get("note", NOTE), supported_evidence_periods=periods,
            standard_mode_label="Raw research rules", evidence=ev, one_year_evidence=ev, one_year_return_pct=ev.return_pct))
    return out
