"""MT5 vs Python, EA by EA (owner 2026-12-21: "compare full profile EA by EA mt5 vs python, including yellow and green marked EAs from today").
MT5 side: the native MT5 reports already on disk (Exness prices, every tick based on real ticks):
  - Best 1-Step profile, 12 EAs: `Best 1-Step 13 Since 2019 2026-12-15/native/<key>` ($100k, 0.5%, Relative Strength excluded = removed from the profile).
  - LIGHT GREEN G7 / G8 USDJPY range breakouts, YELLOW G10 Turnaround Tuesday DE40 (tagged today), YELLOW G1 Donchian scalper XAUUSD (tagged 2026-12-20).
Python side: the SAME trades (same entry time, side, stop distance, target distance, exit times and partial sizes) re-run on Dukascopy real ticks
(Research Data/Dukascopy Ticks; USDJPY before 2026-12-05 from the Gotobi store): entry at the first Dukascopy tick at/after the MT5 entry second (ask for buys,
bid for sells); stop / target placed at the MT5 distances from that entry; if Dukascopy touches the stop (never filled better than the level) or the target
first, the rest exits there; otherwise each exit happens at the first tick at/after the MT5 exit time. Trailing / moved stops are not re-simulated
(those exits use the MT5 exit time). 1R = |MT5 fill - initial stop|; no stop (Turnaround Tuesday) -> 1R = 1% of the entry price.
Both sides GROSS price R (no commission / swap; MT5 costs reported separately). Window 2020-01-01 (owner rule) -> end of each run.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" [only-key ...]"""
import gzip, importlib.util, json, os, sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta, date
from functools import lru_cache
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
TICKS = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
START = int(datetime(2020, 1, 1, tzinfo=UTC).timestamp())
spec = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); b13 = importlib.util.module_from_spec(spec); spec.loader.exec_module(b13)
P = B / 'Best 1-Step 13 Since 2019 2026-12-15/native'
EAS = [('Nasdaq 5M Momentum', 'profile', P / 'nasdaq-5m-candle-momentum'), ('Overnight Bias ORB', 'profile', P / 'overnight-bias-orb'),
       ('Morning Momentum', 'profile', P / 'morning-momentum'), ('Nasdaq Efficiency Breakout', 'profile', P / 'nasdaq-efficiency-breakout'),
       ('US100 Selective ORB V3', 'profile', P / 'us100-selective-orb-v3'), ('ORB VP Volume Confirmed', 'profile', P / 'orb-volume-profile-volume-confirmed'),
       ('USDJPY London Open', 'profile', P / 'usdjpy-london-open-momentum'), ('USDJPY Gotobi', 'profile', P / 'usdjpy-gotobi'),
       ('Gold Breakout QL', 'profile', P / 'gold-breakout-ql'), ('3 Way Gold', 'profile', P / '3-way-gold'), ('EMA3', 'profile', P / 'ema3'),
       ('XAU RSI VWAP', 'profile', P / 'xau-rsi-vwap'),
       ('G7 USDJPY Breakout NYC', 'light green (today)', B / 'USDJPY Range Breakouts Raw 2026-12-20/native/nw-USDJPY-G7_MAIN-all'),
       ('G8 USDJPY Breakout Daily', 'light green (today)', B / 'USDJPY Range Breakouts Raw 2026-12-20/native/nw-USDJPY-G8_MAIN-all'),
       ('G10 Turnaround Tuesday DE40', 'yellow (today)', B / 'DE40 Turnaround Tuesday Raw 2026-12-21/native/nw-DE30-G10_MAIN-all'),
       ('G1 Donchian Scalper XAU', 'yellow (12-20)', B / 'Donchian Scalper Raw 2026-12-20/native/nw-XAUUSD-MAIN-all')]


def positions(d):
    O, D = b13.tables(d); open_ = defaultdict(list); out = []
    for r in D:
        t, sym, typ, dr, vol, px, order, com, swap = b13.ts(r[0]), r[2], r[3], r[4], b13.num(r[5]), b13.num(r[6]), r[7], b13.num(r[8]), b13.num(r[9])
        if dr == 'in':
            sl = b13.num(O[order][6]) if order in O else 0.0; tp = b13.num(O[order][7]) if order in O else 0.0
            p = dict(sym=sym, side=1 if typ == 'buy' else -1, op=t, fill=px, vol=vol, left=vol, sl=sl, tp=tp, cost=com, exits=[]); open_[(sym, p['side'])].append(p); out.append(p)
        else:
            side = -1 if typ == 'buy' else 1; q = open_[(sym, side)]; v = vol
            while v > 1e-9 and q:
                p = q[0]; take = min(v, p['left']); p['left'] -= take; p['cost'] += (com + swap) * take / vol; p['exits'].append((t, px, take)); v -= take
                if p['left'] <= 1e-9: q.pop(0)
    return [p for p in out if p['exits'] and p['left'] <= 1e-9]


@lru_cache(maxsize=48)
def day(sym, d):
    if sym == 'USDJPY' and d < date(2026, 12, 5):
        mm = np.memmap(TICKS / f'CalyxDuka/USDJPY_{d.year}.bin', dtype=[('t', '<i8'), ('b', '<f8'), ('a', '<f8')], mode='r')
        a0 = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() * 1000); i, j = np.searchsorted(mm['t'], [a0, a0 + 86_400_000])
        x = np.array(mm[i:j]); return x['t'], x['b'], x['a']
    f = TICKS / f'CalyxTicks/{sym}/{d}.npz'
    if not f.exists(): return None
    z = np.load(f); t = np.concatenate([z['t0'], z['t0'][0] + np.cumsum(z['dt'], dtype=np.int64)])
    bi = np.concatenate([z['b0'], z['b0'][0] + np.cumsum(z['db'], dtype=np.int64)]); return t, bi / 1000.0, (bi + z['s']) / 1000.0


def span(sym, t0, t1):
    d, d1, parts = datetime.fromtimestamp(t0, UTC).date(), datetime.fromtimestamp(t1, UTC).date(), []
    while d <= d1:
        x = day(sym, d)
        if x is not None and len(x[0]): parts.append(x)
        d += timedelta(days=1)
    if not parts: return None
    return tuple(np.concatenate([p[k] for p in parts]) for k in range(3))


def replay(p):
    side, fill = p['side'], p['fill']; unit = abs(fill - p['sl']) if p['sl'] else 0.01 * fill
    if unit <= 0: return None
    mt5 = sum(v / p['vol'] * side * (px - fill) / unit for _, px, v in p['exits'])
    x = span(p['sym'], p['op'], p['exits'][-1][0] + 120)
    if x is None: return dict(mt5=mt5, py=None, why='no ticks')
    t, b, a = x; i = int(np.searchsorted(t, p['op'] * 1000, 'left'))
    if i >= len(t) or t[i] - p['op'] * 1000 > 120_000: return dict(mt5=mt5, py=None, why='no tick within 2 min of entry')
    e = a[i] if side > 0 else b[i]; q = b if side > 0 else a
    sl = e - side * unit if p['sl'] else None; tp = e + side * abs(p['tp'] - fill) if p['tp'] else None
    py, left, k = 0.0, 1.0, i + 1; how = 'time'
    for te, _, v in p['exits']:
        j = int(np.searchsorted(t, te * 1000, 'left')); j = min(j, len(t) - 1); seg = q[k:j + 1]
        hs = np.flatnonzero(seg <= sl if side > 0 else seg >= sl) if sl is not None else np.zeros(0, int)
        ht = np.flatnonzero(seg >= tp if side > 0 else seg <= tp) if tp is not None else np.zeros(0, int)
        s0 = hs[0] if len(hs) else None; t0 = ht[0] if len(ht) else None
        if s0 is not None and (t0 is None or s0 <= t0):
            px = min(seg[s0], sl) if side > 0 else max(seg[s0], sl); py += left * side * (px - e) / unit; how = 'stop'; left = 0; break
        if t0 is not None:
            py += left * side * (tp - e) / unit; how = 'target'; left = 0; break
        f = v / p['vol']; py += f * side * (q[j] - e) / unit; left -= f; k = j + 1
    gap = side * (fill - e) / unit   # MT5 fill worse (+) / better (-) than Dukascopy at the same second, in R
    return dict(mt5=mt5, py=py, why=how, gap=gap, spread_duka=float(a[i] - b[i]), unit=unit)


def summarize(name, tag, d):
    ps = [p for p in positions(d) if p['op'] >= START]; rows = [(p, replay(p)) for p in ps]
    ok = [(p, r) for p, r in rows if r and r['py'] is not None]
    if not ok: return dict(ea=name, tag=tag, trades=len(ps), compared=0)
    m = np.array([r['mt5'] for _, r in ok]); y = np.array([r['py'] for _, r in ok]); g = np.array([r['gap'] for _, r in ok])
    t0, t1 = ps[0]['op'], ps[-1]['exits'][-1][0]; months = (t1 - t0) / 86400 / 30.44; days = (t1 - t0) / 86400 * 5 / 7
    yrs = defaultdict(lambda: [0.0, 0.0, 0])
    for p, r in ok:
        k = datetime.fromtimestamp(p['op'], UTC).year; yrs[k][0] += r['mt5']; yrs[k][1] += r['py']; yrs[k][2] += 1
    out = dict(ea=name, tag=tag, symbol=ps[0]['sym'], trades=len(ps), compared=len(ok), skipped=len(ps) - len(ok),
               per_month=round(len(ps) / months, 1), per_day=round(len(ps) / days, 2), first=datetime.fromtimestamp(t0, UTC).date().isoformat(),
               last=datetime.fromtimestamp(t1, UTC).date().isoformat(), mt5_r=round(float(m.sum()), 1), py_r=round(float(y.sum()), 1),
               diff_r=round(float(m.sum() - y.sum()), 1), diff_per_trade=round(float((m - y).mean()), 3), mt5_mean=round(float(m.mean()), 3), py_mean=round(float(y.mean()), 3),
               corr=round(float(np.corrcoef(m, y)[0, 1]), 3) if len(ok) > 2 else None, same_sign_pct=round(100 * float(np.mean(np.sign(m) == np.sign(y))), 1),
               within_01r_pct=round(100 * float(np.mean(np.abs(m - y) <= 0.1)), 1), entry_gap_r_median=round(float(np.median(g)), 3),
               mt5_win=round(100 * float(np.mean(m > 0)), 1), py_win=round(100 * float(np.mean(y > 0)), 1),
               py_exits={k: sum(1 for _, r in ok if r['why'] == k) for k in ('stop', 'target', 'time')},
               mt5_costs_usd=round(sum(p['cost'] for p, _ in ok), 2), years={k: [round(v[0], 1), round(v[1], 1), v[2]] for k, v in sorted(yrs.items())},
               skip_reasons={k: sum(1 for _, r in rows if r and r['py'] is None and r['why'] == k) for k in ('no ticks', 'no tick within 2 min of entry')})
    rel = abs(out['diff_r']) / max(abs(out['py_r']), abs(out['mt5_r']), 5)
    if abs(out['diff_per_trade']) <= 0.03 and rel <= 0.15: out['verdict'] = 'IN LINE'
    elif out['diff_r'] < 0: out['verdict'] = 'MT5 MORE CAUTIOUS'
    else: out['verdict'] = 'CHECK' if abs(out['diff_per_trade']) <= 0.08 and rel <= 0.35 else 'OUT OF LINE'
    return out


def report(res):
    L = ['# MT5 vs Python on real ticks, EA by EA (2026-12-21)', '',
         'Same trades re-run on Dukascopy real ticks (compare.py docstring). Gross price R (no commission / swap). From 2020-01-01. "% at 0.5%" = R x 0.5 (no compounding).',
         'MT5 - Python > 0 means MT5 is MORE optimistic than the Python replay. Verdict: IN LINE = |diff| <= 0.03R per trade and <= 15% of the total;',
         'MT5 MORE CAUTIOUS = MT5 below Python beyond that; when MT5 is above Python: CHECK = <= 0.08R and <= 35%, else OUT OF LINE.', '',
         '| EA | Tag | Symbol | Trades | /month | /day | MT5 R | Python R | MT5 - Python R | per trade | % at 0.5% (MT5 / Py) | Corr | Same sign | Within 0.1R | Entry gap (R, median) | Verdict |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in res:
        if not r.get('compared'): L.append(f"| {r['ea']} | {r['tag']} | | {r['trades']} | | | | | | | | | | | | NO DATA |"); continue
        L.append(f"| {r['ea']} | {r['tag']} | {r['symbol']} | {r['trades']} | {r['per_month']} | {r['per_day']} | {r['mt5_r']:+.1f} | {r['py_r']:+.1f} | {r['diff_r']:+.1f} | {r['diff_per_trade']:+.3f} | "
                 f"{r['mt5_r'] * 0.5:+.1f}% / {r['py_r'] * 0.5:+.1f}% | {r['corr']} | {r['same_sign_pct']}% | {r['within_01r_pct']}% | {r['entry_gap_r_median']:+.3f} | {r['verdict']} |")
    prof = [r for r in res if r['tag'] == 'profile' and r.get('compared')]
    if prof:
        m = sum(r['mt5_r'] for r in prof); y = sum(r['py_r'] for r in prof); n = sum(r['compared'] for r in prof)
        L += ['', f"Profile total (12 EAs, {n} trades): MT5 {m:+.1f}R vs Python {y:+.1f}R, difference {m - y:+.1f}R ({(m - y) / n:+.3f}R per trade); at 0.5%: {m * 0.5:+.1f}% vs {y * 0.5:+.1f}%."]
    L += ['', '## By year (MT5 R / Python R / trades)', '']
    for r in res:
        if r.get('compared'): L.append(f"- {r['ea']}: " + ', '.join(f"{k} {v[0]:+.1f} / {v[1]:+.1f} ({v[2]})" for k, v in r['years'].items()))
    L += ['', '## Skipped trades (no Dukascopy ticks)', ''] + [f"- {r['ea']}: {r.get('skipped', 0)} {r.get('skip_reasons', {})}" for r in res if r.get('skipped')]
    L += ['', 'Limits: trailing / moved stops are not re-simulated (those exits use the MT5 exit time); Dukascopy is a different feed (its own prices and spreads);',
          'MT5 entry fills include the tester delay; costs (commission / swap) excluded on both sides. A big difference means the MT5 result depends on its own price feed.']
    (H / 'REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')


def main():
    only = set(sys.argv[1:]); res = []
    for name, tag, d in EAS:
        if only and not any(o.lower() in name.lower() for o in only): continue
        r = summarize(name, tag, d); res.append(r); print(json.dumps({k: r.get(k) for k in ('ea', 'trades', 'compared', 'mt5_r', 'py_r', 'diff_per_trade', 'corr', 'verdict')}), flush=True)
    f = H / ('RESULTS.json' if not only else 'RESULTS_PARTIAL.json'); f.write_text(json.dumps(res, indent=1), encoding='utf-8')
    if not only: report(res)


if __name__ == '__main__':
    main()
