"""Lanes for the Live Profile 10K study (Exness). Each native run of run.py -> trade list with Best 1-Step 13 Since 2019 build.py lane(): R from the INITIAL stop
(unit_risk = $ loss per 1 lot at the first SL), 5-minute floating marks from Exness M1 closes, weekend / holiday flat cut (live-profile rule, crypto exempt).
Window 2020-01-01 -> 2026-12-19 excl. Exness commission the 24 h custom copies do not charge is added per lot (USTEC 0.625, XAUUSD 5.5, USDJPY 2.5, DE30 0.625 ASSUMED);
BTCUSD / UK100 / ETHUSD broker symbols already charged their own commission in the tester. -> lanes.json.gz, EA_STATS.json"""
import gzip, importlib.util, json, statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)
BD.H = H; T0 = datetime(2020, 1, 1, tzinfo=UTC).timestamp(); T1 = datetime(2026, 12, 19, tzinfo=UTC).timestamp(); BD.T0, BD.T1 = T0, T1
CANON = {'USTEC.exm1': 'USTEC', 'XAUUSD.exm1': 'XAUUSD', 'USDJPY.exm1': 'USDJPY', 'DE30.exm1': 'DE30', 'BTCUSD': 'BTCUSD', 'UK100': 'UK100', 'ETHUSD': 'ETHUSD'}
COM = {'USTEC': 0.625, 'XAUUSD': 5.5, 'USDJPY': 2.5, 'DE30': 0.625, 'BTCUSD': 0.0, 'UK100': 0.0, 'ETHUSD': 0.0}
BARS = {'USTEC': ['Best 1-Step Since 2019 2026-12-15', 'Best 1-Step Last Week 2026-12-20'], 'XAUUSD': ['Best 1-Step Since 2019 2026-12-15', 'Best 1-Step Last Week 2026-12-20'],
        'USDJPY': ['Best 1-Step Since 2019 2026-12-15', 'Best 1-Step Last Week 2026-12-20'], 'UK100': ['Best 1-Step Since 2019 2026-12-15'],
        'DE30': ['DE40 Range Breakout Raw 2026-12-21'], 'BTCUSD': ['Aggressive EAs On BTC 2026-12-25'], 'ETHUSD': ['Best 1-Step Add ETH Trend 2026-12-23']}
YEARS = list(range(2020, 2027))


def bars():
    out = {}
    for sym, dirs in BARS.items():
        t = np.empty(0, np.int64); c = np.empty(0)
        for d in dirs:
            m = np.load(B / d / 'bars' / f'{sym}_m1.npy'); mt = m[:, 0].astype(np.int64); keep = mt > (t[-1] if len(t) else -1)
            t = np.concatenate([t, mt[keep]]); c = np.concatenate([c, m[keep, 4]])
        out[sym] = (t, c)
    return out


def yr(t): return datetime.fromtimestamp(t, UTC).year


def stats(cs, t0=T0, t1=T1):
    cs = [c for c in cs if t0 <= c['op'] < t1]; r = [BD.R(c) for c in cs]
    if not r: return dict(trades=0)
    eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.concatenate([[0], eq]))[1:] - eq)); months = (t1 - t0) / (86400 * 30.4375)
    days = len({datetime.fromtimestamp(c['op'], UTC).date() for c in cs})
    neg = -sum(v for v in r if v < 0)
    return dict(trades=len(r), per_month=round(len(r) / months, 2), per_day=round(len(r) / (months * 21.74), 3), R=round(sum(r), 1), win=round(sum(v > 0 for v in r) / len(r), 3),
                PF=round(sum(v for v in r if v > 0) / neg, 3) if neg else None, avg_R=round(sum(r) / len(r), 3), maxDD_R=round(dd, 1), R_per_DD=round(sum(r) / dd, 2) if dd else None,
                avg_win=round(statistics.mean([v for v in r if v > 0]), 3) if any(v > 0 for v in r) else None, avg_loss=round(statistics.mean([v for v in r if v < 0]), 3) if neg else None)


def main():
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); pos0 = BD.positions; lanes = {}; info = {}
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = CANON[p['sym']]
        return P
    BD.positions = positions
    for d in sorted((H / 'native').iterdir()):
        if not (d / 'trades.json.gz').exists(): continue
        k = d.name; BD.NAME = {k: k}; cs, st, med = BD.lane(k, W, BR)
        for c in cs: c['unit_commission'] -= COM[c['symbol']]
        lanes[k] = cs; y0 = datetime(2024, 1, 1, tzinfo=UTC).timestamp()
        info[k] = dict(symbol=cs[0]['symbol'] if cs else None, transform=st, all=stats(cs), dev_2020_23=stats(cs, T0, y0), since_2024=stats(cs, y0, T1),
                       years={y: round(sum(BD.R(c) for c in cs if yr(c['op']) == y), 1) for y in YEARS},
                       years_n={y: sum(1 for c in cs if yr(c['op']) == y) for y in YEARS}, first=datetime.fromtimestamp(min(c['op'] for c in cs), UTC).date().isoformat() if cs else None)
        a = info[k]['all']; print(f"{k:38s} n {a.get('trades',0):5d} R {a.get('R',0):+7.1f} PF {a.get('PF')} win {a.get('win')} DD {a.get('maxDD_R')} first {info[k]['first']} {st}", flush=True)
    with gzip.open(H / 'lanes.json.gz', 'wt', encoding='utf-8') as f: json.dump(lanes, f, separators=(',', ':'))
    (H / 'EA_STATS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


if __name__ == '__main__': main()
