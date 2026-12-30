# Steady 12 - last week + this week (2026-12-30)
Owner: "sim steady profile results for the last week and this week". FTMO terminal not running -> Exness prices (isolated tester, Model 4 real ticks, data to 2026-12-30 13:36 UTC).
run.py (14 native runs of Packages/Steady12 FIRM-STEADY12-20261229-NAS14, DI ON) -> build.py (weekend / Christmas flat, marks) -> week.py (fresh FTMO 1-Step account from Mon 12-21,
Steady one-click guard rules, see docstring) -> WEEKS.json, graph.py -> WEEKS.png. Trades are counted on the day they close.
$10k guard: last week 19 trades -2.46R (-$86), this week 8 trades -0.71R (-$49), end $9,865, low $9,823; no FTMO limit touched. $10k no guard: same trades, -$142 / -$47.
$100k guard: 18 / 7 trades, -1.92R / -0.98R (-$943 / -$484); 2 entries refused (NEB 12-24 open risk 2.5%, ONB 12-29 daily reserve). No guard -2.46R / -0.71R.
Limits: Exness not FTMO prices; Gold Breakout pending-order reservation and the P5 priority close not modelled; 3 s spacing treated as wait-and-retry (first pass blocked 3 entries, corrected).

## v2 (2026-12-30, owner "fix the week sim and rerun it"; v1 outputs kept in v1/)
week.py now reserves the Gold Breakout XAU + BTC PENDING stop orders like the live guard (pair counted once per magic, in the 2.5% total / symbol cap / 2.5% daily reserve
of every other EA), from the native report's Orders table; Gold Breakout entries never skip (minimum lot). Natives re-run (bars to 12-30 14:09 UTC) but the MT5 tester only
tests COMPLETE days: every run ends 2026-12-30 00:00, so today's trades are still not in (rerun tomorrow, or use the shifted custom symbol trick).
Steady $10k guard: last week 18 trades -1.95R (-$102), this week 7 trades -0.98R (-$62), end $9,836; blocked NEB 12-24 (open 2.5%) + ONB short 12-29 (daily reserve), NQ B2 12-24 shrunk.
Live FTMO Mon-Tue -$80.49 vs v2 sim -$62.07 (v1 -$49.26): Donchian 12-29 live 0.01 (sim 0.02, the sim's reserve room was ~$1 above the 0.02 risk: FTMO stops / lots differ slightly),
ONB short live 0.07 +$5.05 (sim blocked), manual US100 -$0.39, fills +$0.9. Current 12 $10k guard: last week -$64 (v1 -$39), this week -$69.
