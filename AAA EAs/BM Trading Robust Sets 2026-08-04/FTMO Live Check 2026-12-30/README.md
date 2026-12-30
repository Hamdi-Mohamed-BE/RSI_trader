# FTMO live account vs sims (2026-12-30)

Owner: "I ran Current 12 last week and Steady since Monday, why am I 240+ in red instead of what you showed me?"
READ-ONLY fetch of the open FTMO MT5 (fetch.py -> LIVE-FTMO.json, account data, local only, do not commit).

Account: start $10,000 (2026-12-20), balance $9,716.48 (closed -$283.52), equity $9,689.97 (2 gold trades open, -$26.49).
Sims shown before: Current 12 last week -$38.85 + Steady this week -$49.26 = -$88.11. Gap -$195.4:

| Cause | $ |
|---|---|
| Last week the account ran the OLD Current roster: Gold EMA3 (removed 12-26) | -41.68 |
| Old roster: XAU RSI VWAP (removed from Current 12-29) | -38.18 |
| Old roster had no Range Breakout / NightFollow (sim +20.82 / +26.75) | -47.57 |
| NEB: sim took 2 trades (-77.10), live 1 (-48.37) | +28.73 |
| USDJPY London / GBQL / Nasdaq 5M fill and size differences | -7.80 |
| Tue 12-29 Donchian opened 0.01 lot live vs 0.02 in the sim (daily 2.5% reserve nearly full: the sim ignored the BTC pending pair, ~$49) | -23.97 |
| Tue 12-29 ONB short 0.07 lot vs 0.25 (same reserve) | -7.76 |
| Manual US100 trade 12-28 (magic 0) | -0.39 |
| Other fill differences Mon-Tue | +0.89 |
| Wed 12-30 trades not in the sim data at all (RSI VWAP -47.08, GBQL -9.28, Gotobi -1.28) | -57.64 |
| **Total** | **-195.4** |

Same trades match within a few dollars. Guard reserve rebuilt from the order history (the Common\Files blocked-entries log on this PC has no live rows:
the EAs probably run on the VPS), so the Donchian / ONB shrink cause is reconstructed, not read from the guard log.
Sim fix needed: Steady Last Two Weeks/week.py does not reserve the BTC pending pair in the daily reserve / caps.
