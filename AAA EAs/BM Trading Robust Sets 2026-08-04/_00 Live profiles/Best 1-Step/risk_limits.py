"""2026-12-24 owner: "it should count the risk on the trade, not assume that each trade is 0.5% ... dynamic based on the open and pending orders; and it's fine if all goes up to 2.7%,
at max 2.8% risk per day is fine".
The guard already counts each trade's real loss at its stop (volume x stop distance, positions + pending orders with an SL; Gold Breakout pair once, oco_pair.py); 0.5% is only the
per-entry maximum. Change here (FTMO guards only): total open risk cap FTMOOpenRiskPercent 2.5 -> 2.8 and the FTMO 1-Step daily loss reserve FTMO1DailyReservePercent 2.5 -> 2.8
(new entries stop when today's loss + the open risk would exceed 2.8%; the day latches at -2.8%; FTMO's own daily limit is 3%, so 0.2% is left for slippage / gaps)."""
import re


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


def guard(g):
    g = sub1(g, 'input double FTMOOpenRiskPercent=2.5;', 'input double FTMOOpenRiskPercent=2.8;   // 2026-12-24 owner: 2.5 -> 2.8')
    g = sub1(g, 'input double FTMO1DailyReservePercent=2.5;', 'input double FTMO1DailyReservePercent=2.8;   // 2026-12-24 owner: 2.5 -> 2.8')
    return g


def installer(s):
    s = sub1(s, "$inputs['FTMO1DailyReservePercent']='2.5'", "$inputs['FTMO1DailyReservePercent']='2.8'   # 2026-12-24 owner: 2.5 -> 2.8")
    n1 = s.count('2.5%'); n2 = s.count('*0.025'); assert n1 == 8 and n2 == 3, (n1, n2)
    return s.replace('2.5%', '2.8%').replace('*0.025', '*0.028')
