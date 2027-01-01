"""BTC Day Trade Search: BTC / ETH pair trade (owner 2026-12-31, reel curtisfennell.215 Dhg1iiwg9Us: "one runs ahead, the other falls behind: short the first, buy the second,
wait for them to come back together" - Gatev, Goetzmann & Rouwenhorst 2006 distance method). Rules fixed before running:
  spread = ln(BTC) - beta x ln(ETH), beta + mean + sd from the previous 720 H1 closes (30 days, OLS); z on each H1 close.
  z >= +2 -> short BTC / long ETH; z <= -2 -> long BTC / short ETH; equal dollar notional per leg. Exit when z crosses 0; stop at |z| >= 3.5 (checked on H1 closes);
  time stop 7 days; flat Friday 20:00 UTC (FTMO funded weekend rule), no entries Friday after 16:00 UTC. Fills at the next H1 open (M1 open) with that bar's spread.
  R = 1.5 sd of the spread x leg notional (the planned entry-to-stop distance). Costs: FTMO 0.032% of notional per side on both legs (ETH rate ASSUMED = BTC).
FTMO M1 data: ETH only from 2023-05-29, so the test runs 2023-06-29 -> data end. -> PAIR.json"""
import json, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc; COM = 0.00032; F = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
dt_ = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]


def h1(name, pt):
    r = np.fromfile(F / f'{name}_m1.bin', dtype=dt_); r = r[r['t'] >= int(datetime(2023, 5, 29, tzinfo=UTC).timestamp())]
    hr = r['t'] // 3600; first = np.r_[True, hr[1:] != hr[:-1]]; last = np.r_[hr[1:] != hr[:-1], True]
    return {int(h): (o, c, s * pt) for h, o, c, s in zip(hr[first], r['o'][first], r['c'][last], r['s'][first])}


B, E = h1('BTCUSD', 0.01), h1('ETHUSD', 0.01)
hours = sorted(set(B) & set(E)); bc = np.log([B[h][1] for h in hours]); ec = np.log([E[h][1] for h in hours])
LB = 720; trades = []; pos = None
for i in range(LB, len(hours) - 1):
    h = hours[i]; nxt = hours[i + 1]; t = datetime.fromtimestamp(h * 3600, UTC)
    x, y = ec[i - LB:i], bc[i - LB:i]; beta = np.polyfit(x, y, 1)[0]; sp = y - beta * x; m, sd = sp.mean(), sp.std()
    if sd <= 0: continue
    z = (bc[i] - beta * ec[i] - m) / sd
    fri_close = t.weekday() == 4 and t.hour >= 19 or t.weekday() >= 5
    if pos:
        zz = (bc[i] - pos['beta'] * ec[i] - pos['m']) / pos['sd']
        why = ('target' if zz * pos['dir'] <= 0 else 'stop' if abs(zz) >= 3.5 else 'time' if h - pos['h'] >= 7 * 24 else 'friday' if fri_close else None)
        if why:
            bo, eo = B[nxt][0], E[nxt][0]; d = pos['dir']   # d=+1: short BTC / long ETH
            bx = bo + (B[nxt][2] if d > 0 else 0); ex = eo + (0 if d > 0 else E[nxt][2])
            pnl = (-d * (bx - pos['bp']) / pos['bp'] + d * (ex - pos['ep']) / pos['ep'])
            com = COM * (2 + (bx / pos['bp']) + (ex / pos['ep']))
            trades.append((pos['t0'], nxt * 3600, (pnl - com) / pos['R'], com / pos['R'], why)); pos = None
        continue
    if fri_close or (t.weekday() == 4 and t.hour >= 16) or abs(z) < 2: continue
    d = 1 if z > 0 else -1; bo, eo = B[nxt][0], E[nxt][0]
    bp = bo + (0 if d > 0 else B[nxt][2]); ep_ = eo + (E[nxt][2] if d > 0 else 0)   # buys pay the spread
    pos = dict(dir=d, h=nxt, t0=nxt * 3600, bp=bp, ep=ep_, beta=beta, m=m, sd=sd, R=1.5 * sd)
END = datetime.fromtimestamp(hours[-1] * 3600, UTC).strftime('%Y-%m-%d')
v = np.array([q[2] for q in trades]); eq = np.cumsum(v); mo = (hours[-1] - hours[LB]) / 24 / 30.4375
years = {}
for q in trades: y = datetime.fromtimestamp(q[0], UTC).year; years[y] = round(years.get(y, 0) + q[2], 1)
why = {}
for q in trades: why[q[4]] = why.get(q[4], 0) + 1
out = dict(start=datetime.fromtimestamp(hours[LB] * 3600, UTC).strftime('%Y-%m-%d'), end=END, trades=len(v), per_month=round(len(v) / mo, 1), per_day=round(len(v) / mo / 21.74, 2),
           R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2), win=round(100 * float((v > 0).mean()), 1),
           dd=round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1), commission_R=round(float(sum(q[3] for q in trades)), 1), exits=why, years=years)
print(out); (H / 'PAIR.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
