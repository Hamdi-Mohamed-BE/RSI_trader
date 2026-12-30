"""Addendum A (PLAN.md): reverse-engineering fit of the Event Stack to the reel's stats on 2020-26, then ONE look at 2017-2019.
Run from AAA EAs/EA store: uv run --with numpy --with numba --with matplotlib python "<this>" -> FIT.json, FIT.png"""
import importlib.util, itertools, json, os, re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
import numba as nb
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS'
FOMC = [date(int(x[:4]), int(x[4:6]), int(x[6:])) for x in re.findall(r'\d{8}', (B / 'FOMC Gold Presser EA 2026-12-15/EA/FomcDates.mqh').read_text().split('{')[1].split('}')[0])]
SWL, SWS, NOT = -7.10, 0.26, 100000.0
WORLDS = {'FIT 2020-26': ('US100_hyb2020_m1.bin', date(2020, 1, 1), date(2026, 12, 19)), 'TEST 2017-19': ('US100_duka1720_m1.bin', date(2017, 1, 1), date(2020, 1, 1))}
LEGS = ['E1 pre-FOMC', 'E2 expiry', 'E3 after expiry', 'E4 Monday', 'E5 weak close']


class World:
    def __init__(self, name):
        f, self.d0, self.d1 = WORLDS[name]; a = np.fromfile(CF / f, dtype=DT); self.T, self.O, self.Hh, self.Ll, self.SP = a['t'], a['o'], a['h'], a['l'], a['s'] * 0.01
        self.TS = set(self.T.tolist()); dd = [self.d0 - timedelta(days=400) + timedelta(i) for i in range((self.d1 - self.d0).days + 400)]
        self.alld = [d for d in dd if self.at(d, 570) and self.at(d, 955)]; self.days = [d for d in self.alld if self.d0 <= d < self.d1]
        self.ix = {d: i for i, d in enumerate(self.alld)}; self.close = np.array([self.px(self.at(d, 955)) for d in self.alld])
        self.sma = np.array([self.close[max(0, i - 200):i].mean() if i >= 200 else np.nan for i in range(len(self.alld))])   # SMA200 of the PREVIOUS 200 closes
    def at(self, d, m):
        e = W.ny_epoch(d, m); return e if e in self.TS else None
    def px(self, e): return self.O[np.searchsorted(self.T, e)]
    def prev(self, d): i = self.ix.get(d); return self.alld[i - 1] if i else None
    def nxt(self, d): i = self.ix.get(d); return self.alld[i + 1] if i is not None and i + 1 < len(self.alld) else None
    def trend(self, d):
        i = self.ix[d]; return 0 if np.isnan(self.sma[i]) else (1 if self.close[i - 1] > self.sma[i] else -1)


def variants(w):
    """leg -> {timing label: [(t_in, t_out, signal_day)]}"""
    V = {l: defaultdict(list) for l in LEGS}
    def add(l, k, d0, m0, d1, m1, sd):
        if d0 is None or d1 is None or not (w.d0 <= sd < w.d1): return
        a, b = w.at(d0, m0), w.at(d1, m1)
        if a and b and b > a: V[l][k].append((a, b, sd))
    for f in FOMC:
        if f not in w.ix: continue
        p1 = w.prev(f); p2 = w.prev(p1) if p1 else None
        for en, (dd, mm) in {'t-2 15:55': (p2, 955), 't-1 09:30': (p1, 570), 't-1 15:55': (p1, 955)}.items():
            for ex, me in {'t 09:30': 570, 't 13:55': 835}.items(): add(LEGS[0], f'{en} -> {ex}', dd, mm, f, me, f)
    fridays = {}
    for d in w.alld:
        if d.weekday() == 4 or (d.weekday() == 3 and w.nxt(d) and w.nxt(d).weekday() == 0): fridays.setdefault(d.isocalendar()[:2], d)   # last session of the week
    weekly = sorted(fridays.values()); monthly = []
    for y in range(w.d0.year - 1, w.d1.year + 1):
        for m in range(1, 13):
            d = date(y, m, 1); d += timedelta((4 - d.weekday()) % 7) + timedelta(14)
            if d in w.ix: monthly.append(d)
            elif d - timedelta(1) in w.ix: monthly.append(d - timedelta(1))
    for fq, lst in (('monthly', monthly), ('weekly', weekly)):
        for x in lst:
            p, n = w.prev(x), w.nxt(x)
            add(LEGS[1], f'{fq} Thu 15:55 -> Fri 15:55', p, 955, x, 955, x); add(LEGS[1], f'{fq} Fri 09:30 -> 15:55', x, 570, x, 955, x)
            add(LEGS[1], f'{fq} Fri 09:30 -> 12:00', x, 570, x, 720, x); add(LEGS[1], f'{fq} Fri 12:00 -> 15:55', x, 720, x, 955, x)
            if n:
                add(LEGS[2], f'{fq} next 09:30 -> 15:55', n, 570, n, 955, n); add(LEGS[2], f'{fq} next 09:30 -> 12:00', n, 570, n, 720, n)
                add(LEGS[2], f'{fq} 15:55 -> next 09:30', x, 955, n, 570, n); add(LEGS[2], f'{fq} 15:55 -> next 15:55', x, 955, n, 955, n)
    wk = defaultdict(list)
    for d in w.alld: wk[d.isocalendar()[:2]].append(d)
    ks = sorted(wk)
    for i, k in enumerate(ks):
        if not i: continue
        first, pl = wk[k][0], wk[ks[i - 1]][-1]; ppl = w.prev(pl)
        fri = None if not ppl else (1 if w.close[w.ix[pl]] > w.close[w.ix[ppl]] else -1)
        for cond in ('any', 'Fri up', 'Fri down'):
            if cond == 'Fri up' and fri != 1: continue
            if cond == 'Fri down' and fri != -1: continue
            add(LEGS[3], f'{cond} Mon 09:30 -> 15:55', first, 570, first, 955, first); add(LEGS[3], f'{cond} Mon 09:30 -> 12:00', first, 570, first, 720, first)
            add(LEGS[3], f'{cond} Mon 12:00 -> 15:55', first, 720, first, 955, first); add(LEGS[3], f'{cond} Fri 15:55 -> Mon 09:30', pl, 955, first, 570, first)
    for i, d in enumerate(w.alld):
        if i < 1 or not w.nxt(d): continue
        n = w.nxt(d); c, pc = w.close[i], w.close[i - 1]; sig = []
        last_of_week = n.isocalendar()[:2] != d.isocalendar()[:2]
        if last_of_week:
            k = ks.index(d.isocalendar()[:2])
            if k and c < w.close[w.ix[wk[ks[k - 1]][-1]]]: sig.append('week down')
        if c < pc: sig.append('day down')
        if c < pc * 0.99: sig.append('day down >1%')
        a_, b_ = w.at(d, 570), w.at(d, 955); i0, i1 = np.searchsorted(w.T, a_), np.searchsorted(w.T, b_); hi, lo = w.Hh[i0:i1].max(), w.Ll[i0:i1].min()
        if hi > lo and (c - lo) / (hi - lo) <= 0.2: sig.append('bottom 20% of range')
        for sg in sig:
            for hd, m in (('next 09:30', 570), ('next 12:00', 720), ('next 15:55', 955)): add(LEGS[4], f'{sg} -> {hd}', d, 955, n, m, n)
    return V


@nb.njit(cache=True)
def sim(T, O, Hh, Ll, SP, ins, outs, side, tp_pct, sl_pct, R, P):
    for j in range(len(ins)):
        i0 = np.searchsorted(T, ins[j]); i1 = np.searchsorted(T, outs[j]); s = side[j]
        f = O[i0] + (SP[i0] if s > 0 else 0.0); lots = NOT_ / f
        tp = f * (1 + s * tp_pct / 100) if tp_pct > 0 else 0.0; sl = f * (1 - s * sl_pct / 100) if sl_pct > 0 else 0.0
        px = O[i1] + (SP[i1] if s < 0 else 0.0); xt = T[i1]
        for k in range(i0, i1):
            sp = SP[k]; o = O[k] + (sp if s < 0 else 0.0); h = Hh[k] + (sp if s < 0 else 0.0); l = Ll[k] + (sp if s < 0 else 0.0)
            if k > i0:
                if sl > 0 and ((s > 0 and o <= sl) or (s < 0 and o >= sl)): px = o; xt = T[k]; break
                if tp > 0 and ((s > 0 and o >= tp) or (s < 0 and o <= tp)): px = o; xt = T[k]; break
            if sl > 0 and ((s > 0 and l <= sl) or (s < 0 and h >= sl)): px = sl; xt = T[k]; break
            if tp > 0 and ((s > 0 and h >= tp) or (s < 0 and l <= tp)) and k > i0: px = tp; xt = T[k]; break
        n = 0
        for dd in range(ins[j] // 86400, xt // 86400):
            wd = (dd + 3) % 7
            if wd == 4: n += 3
            elif wd <= 3: n += 1
        R[j] = ((px - f) * s * lots + (SWL_ if s > 0 else SWS_) * lots * n) / (0.01 * NOT_); P[j] = (px - f) * s


NOT_, SWL_, SWS_ = NOT, SWL, SWS
EXITS = [(0.0, 0.0), (0.25, 0.0), (0.5, 0.0), (1.0, 0.0), (0.0, 1.0), (0.25, 1.0), (0.5, 1.0), (1.0, 1.0)]


def leg_trades(w, V):
    """every leg variant -> dict(op, year, R, P)"""
    out = {}
    for l in LEGS:
        for k, lst in V[l].items():
            ins = np.array([a for a, b, sd in lst], np.int64); outs = np.array([b for a, b, sd in lst], np.int64); tr = np.array([w.trend(sd) for a, b, sd in lst])
            for dname, dsg in (('LONG', 1.0), ('SHORT', -1.0)):
                for fl in ('no filter', 'above SMA200', 'below SMA200'):
                    m = np.ones(len(ins), bool) if fl == 'no filter' else (tr == 1) if fl == 'above SMA200' else (tr == -1)
                    if m.sum() == 0: continue
                    for tp, sl in EXITS:
                        R = np.zeros(m.sum()); P = np.zeros(m.sum()); sim(w.T, w.O, w.Hh, w.Ll, w.SP, ins[m], outs[m], np.full(m.sum(), dsg), tp, sl, R, P)
                        out[(l, k, dname, fl, tp, sl)] = (ins[m], R, P)
    return out


def stats(ops, R, P, years):
    if len(R) == 0: return None
    o = np.argsort(ops); R, P, ops = R[o], P[o], ops[o]; e = np.cumsum(R); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e))
    yr = np.array([datetime.fromtimestamp(int(t), UTC).year for t in ops]); gl = -R[R < 0].sum(); yrs = {int(y): round(float(R[yr == y].sum()), 2) for y in years}
    return dict(trades=int(len(R)), R=round(float(R.sum()), 2), PF=round(float(R[R > 0].sum() / gl), 3) if gl > 0 else 99.0, win=round(100 * float((R > 0).mean()), 1),
                DD=round(dd, 2), RDD=round(float(R.sum()) / dd, 2) if dd > 0 else 99.0, years=yrs, pos_years=sum(1 for v in yrs.values() if v > 0),
                nq_per_year=round(float(P.sum()) * 20 / len(years)))


def score(m, ny):
    return min(m['PF'] / 1.7, 1.5) + min(m['win'] / 68, 1.2) + m['pos_years'] / ny


def main():
    wf = World('FIT 2020-26'); yrs = list(range(2020, 2027)); V = variants(wf); LT = leg_trades(wf, V); print('variants', len(LT), flush=True)
    best = {}
    for l in LEGS:
        rows = [(k, stats(*v, yrs)) for k, v in LT.items() if k[0] == l]
        rows = [(k, m) for k, m in rows if m and m['trades'] >= 20 and m['PF'] >= 1.3]
        rows.sort(key=lambda x: -score(x[1], 7)); best[l] = rows[:5]
        for k, m in rows[:5]: print(l, k[1:], {x: m[x] for x in ('trades', 'R', 'PF', 'win', 'pos_years', 'nq_per_year')}, flush=True)
    fits = []
    for combo in itertools.product(*[[None] + [k for k, _ in best[l]] for l in LEGS]):
        ks = [k for k in combo if k]
        if not ks: continue
        ops = np.concatenate([LT[k][0] for k in ks]); R = np.concatenate([LT[k][1] for k in ks]); P = np.concatenate([LT[k][2] for k in ks]); m = stats(ops, R, P, yrs)
        ok = m['PF'] >= 1.7 and m['win'] >= 68 and m['pos_years'] == 7 and m['nq_per_year'] >= 39000
        fits.append((ok, m['RDD'] if ok else score(m, 7) + min(m['nq_per_year'] / 39000, 1), ks, m))
    meet = [f for f in fits if f[0]]; print('combinations', len(fits), 'meeting all four', len(meet), flush=True)
    pool = sorted(meet if meet else fits, key=lambda f: -f[1]); top = pool[0]
    out = dict(meeting_all_four=len(meet), combinations=len(fits), fit=dict(legs=[list(map(str, k)) for k in top[2]], fit_stats=top[3]),
               top10=[dict(legs=[list(map(str, k)) for k in f[2]], stats=f[3]) for f in pool[:10]], per_leg_top5={l: [dict(v=list(map(str, k)), m=m) for k, m in best[l]] for l in LEGS})
    # ONE look at 2017-2019: the fit unchanged
    wt = World('TEST 2017-19'); Vt = variants(wt); ty = [2017, 2018, 2019]; parts = []
    for k in top[2]:
        l, tk, dname, fl, tp, sl = k; lst = Vt[l].get(tk, [])
        ins = np.array([a for a, b, sd in lst], np.int64); outs = np.array([b for a, b, sd in lst], np.int64); tr = np.array([wt.trend(sd) for a, b, sd in lst])
        m = np.ones(len(ins), bool) if fl == 'no filter' else (tr == 1) if fl == 'above SMA200' else (tr == -1)
        Rr = np.zeros(m.sum()); Pp = np.zeros(m.sum()); sim(wt.T, wt.O, wt.Hh, wt.Ll, wt.SP, ins[m], outs[m], np.full(m.sum(), 1.0 if dname == 'LONG' else -1.0), tp, sl, Rr, Pp)
        parts.append((ins[m], Rr, Pp, l)); out.setdefault('test_by_leg', {})[l] = stats(ins[m], Rr, Pp, ty)
    out['test_2017_2019'] = stats(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts]), ty)
    (H / 'FIT.json').write_text(json.dumps(out, indent=1, default=str)); print('FIT', out['fit'], '\nTEST', out['test_2017_2019'], flush=True)
    # graph
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    matplotlib.rcParams['text.parse_math'] = False; fig, axs = plt.subplots(1, 2, figsize=(21, 7), gridspec_kw=dict(width_ratios=[2.2, 1]))
    allp = [(LT[k][0], LT[k][1]) for k in top[2]]; ops = np.concatenate([a for a, _ in allp]); R = np.concatenate([b for _, b in allp]); o = np.argsort(ops)
    tops = np.concatenate([p[0] for p in parts]); tR = np.concatenate([p[1] for p in parts]); to = np.argsort(tops)
    ax = axs[0]; ax.plot([datetime.fromtimestamp(int(t), UTC) for t in tops[to]], np.cumsum(tR[to]), color='#c0392b', lw=2, label=f"2017-19 never searched: {out['test_2017_2019']['trades']} trades, {out['test_2017_2019']['R']:+.1f}R, PF {out['test_2017_2019']['PF']}, win {out['test_2017_2019']['win']}%")
    base = tR.sum(); ax.plot([datetime.fromtimestamp(int(t), UTC) for t in ops[o]], base + np.cumsum(R[o]), color='#2e7d4f', lw=2, label=f"2020-26 fitted: {top[3]['trades']} trades, {top[3]['R']:+.1f}R, PF {top[3]['PF']}, win {top[3]['win']}%, {top[3]['pos_years']}/7 years, ${top[3]['nq_per_year']:,}/NQ contract/yr")
    ax.axvline(datetime(2020, 1, 1, tzinfo=UTC), color='grey', ls='--'); ax.legend(fontsize=9, frameon=False, loc='upper left'); ax.grid(alpha=.25); ax.set_ylabel('cumulative R')
    ax.set_title('Best fit to the reel\'s stats, legs: ' + ' + '.join(f"{k[0].split()[0]} {k[2].lower()} {k[1]}{'' if k[3] == 'no filter' else ' [' + k[3] + ']'}{'' if not k[4] else ' TP ' + str(k[4]) + '%'}{'' if not k[5] else ' SL ' + str(k[5]) + '%'}" for k in top[2]), fontsize=8.5, wrap=True)
    ax = axs[1]; lab = ['reel claim', '2020-26 fit', '2017-19 test']; tst = out['test_2017_2019']
    vals = [[1.7, top[3]['PF'], tst['PF']], [68, top[3]['win'], tst['win']]]; x = np.arange(3)
    ax.bar(x - .2, vals[0], .38, color=['grey', '#2e7d4f', '#c0392b'], label='PF'); ax2 = ax.twinx(); ax2.bar(x + .2, vals[1], .38, color=['#bbbbbb', '#8fc9a6', '#e6a39b'], label='win %')
    for xi, v in zip(x, vals[0]): ax.text(xi - .2, v + .02, f'PF {v}', ha='center', fontsize=9)
    for xi, v in zip(x, vals[1]): ax2.text(xi + .2, v + .5, f'{v}%', ha='center', fontsize=9)
    ax.set_xticks(x, lab); ax.set_ylabel('profit factor'); ax2.set_ylabel('win rate %'); ax.set_title('PF and win rate: claim vs fit vs unseen years', fontsize=10)
    fig.suptitle(f"Event Stack: reverse-engineering fit to the reel ({len(LT):,} leg variants, {len(fits):,} combinations; {len(meet)} meet all four claims on 2020-26) - fit numbers are NOT evidence", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig(H / 'FIT.png', dpi=90)


if __name__ == '__main__': main()
