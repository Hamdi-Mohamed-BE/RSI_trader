"""2026-12-23 owner: "show me difference for this ongoing week! DI on did not trade today or yesterday". No MT5 terminal runs on this PC and the tester treats
Fridays as closed, so: Nasdaq 5M signal re-computed from Dukascopy USTEC (usatechidxusd) bid ticks -> M5 bars (UTC), EA rule (src_7d5ce7953b20.mqh): 09:30 NY M5 bar,
direction = close vs EMA12 of M5 closes; DI ON also needs +DI14 > -DI14 (MT5 iADX math) on that bar. Checked first on 2026-12-01 -> 12-18 against the native DI ON / OFF
runs. Dukascopy is a different feed than the broker: a close very near the EMA or DI lines very close can flip. 12-23 ticks = scratch download up to the run time."""
import importlib.util, sys
from datetime import date, datetime, timedelta, timezone
import numpy as np
s = importlib.util.spec_from_file_location('ticks', r'C:\Users\hama101\Desktop\geek\ai trader\AAA EAs\Research Data\Dukascopy Ticks\ticks.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
SCR = r'C:\Users\hama101\AppData\Local\Temp\claude\s\439162382827\scratchpad\ticks'
t, b, a = T.span('USTEC', '2026-11-20', '2026-12-23')
T.ROOT = __import__('pathlib').Path(SCR); t2, b2, a2 = T.load('USTEC', date(2026, 12, 23)); t, b = np.r_[t, t2], np.r_[b, b2]
k = (t // 300000); idx = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; ends = np.r_[idx[1:], len(k)]
bt = k[idx] * 300; o = b[idx]; c = b[ends - 1]; h = np.maximum.reduceat(b, idx); l = np.minimum.reduceat(b, idx)
al = 2 / 13; ema = np.empty(len(c)); ema[0] = c[0]
for i in range(1, len(c)): ema[i] = c[i] * al + ema[i - 1] * (1 - al)
pdi = np.zeros(len(c)); mdi = np.zeros(len(c)); ap = 2 / 15
for i in range(1, len(c)):
    up, dn = h[i] - h[i - 1], l[i - 1] - l[i]; up = max(up, 0); dn = max(dn, 0)
    if up > dn: dn = 0
    elif up < dn: up = 0
    else: up = dn = 0
    tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])); pp = 100 * up / tr if tr else 0; mm = 100 * dn / tr if tr else 0
    pdi[i] = pp * ap + pdi[i - 1] * (1 - ap); mdi[i] = mm * ap + mdi[i - 1] * (1 - ap)
for i in range(len(bt)):
    u = datetime.fromtimestamp(int(bt[i]), timezone.utc); ny = u - timedelta(hours=5)
    if ny.hour == 9 and ny.minute == 30 and ny.date() >= date(2026, 12, 1):
        d = 1 if c[i] > ema[i] else -1; agree = (pdi[i] > mdi[i]) if d > 0 else (mdi[i] > pdi[i])
        print(ny.strftime('%a %m-%d'), 'close', round(c[i], 1), 'ema12', round(ema[i], 1), 'diff', round(c[i] - ema[i], 1), '+DI', round(pdi[i], 1), '-DI', round(mdi[i], 1),
              'signal', 'LONG' if d > 0 else 'SHORT', 'DI', 'agrees' if agree else 'BLOCKS')
