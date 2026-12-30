"""Steady optimisation (PLAN.md + Addendum A): trade-level exit replay of the 6 never-optimised Steady EAs on their native FTMO-price entries.
Pass A (structure): direction / one weekday removed / entry-time half, original exits (= native result). Pass B (PIPELINE 5.2a exit grid) on the pass-A pick.
Dev 2020-01-01 -> 2023-12-19, validation -> 2024-12-19, OOS -> 2026-12-19. Run from AAA EAs/EA store:
uv run --with numpy --with numba --with matplotlib python "<this>" prep | parity | search [key ...] | gates | graph"""
import gzip, importlib.util, itertools, json, math, os, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness as RB  # noqa: E402
D = lambda *a: int(datetime(*a, tzinfo=UTC).timestamp())
T0, TV, TO, T1 = D(2020, 1, 1), D(2023, 12, 19), D(2024, 12, 19), D(2026, 12, 19); D21 = (D(2021, 1, 4), D(2021, 10, 1))
KEYS6 = ['nasdaq-efficiency-breakout', 'usdjpy-gotobi', 'donchian-scalper', 'xau-rsi-vwap', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed']
KEYS16 = ['ema3', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']   # Addendum B
KEYS = KEYS6 + KEYS16
SYM = {'nasdaq-efficiency-breakout': 'USTEC', 'usdjpy-gotobi': 'USDJPY', 'donchian-scalper': 'XAUUSD', 'xau-rsi-vwap': 'XAUUSD', 'us100-selective-orb-v3': 'USTEC',
       'orb-volume-profile-volume-confirmed': 'XAUUSD', 'ema3': 'XAUUSD', 'usdjpy-breakout-nyc': 'USDJPY', 'usdjpy-breakout-daily': 'USDJPY'}
NAME = {'nasdaq-efficiency-breakout': 'Nasdaq Efficiency Breakout', 'usdjpy-gotobi': 'USDJPY Gotobi', 'donchian-scalper': 'Gold Donchian Scalper', 'xau-rsi-vwap': 'XAU RSI VWAP',
        'us100-selective-orb-v3': 'US100 Selective ORB V3', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed (gold)', 'ema3': 'EMA3 (gold H4)', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily'}
TEXIT = {'nasdaq-efficiency-breakout': 'NY955', 'us100-selective-orb-v3': 'NY955', 'orb-volume-profile-volume-confirmed': 'NY955', 'usdjpy-gotobi': 'UTC90',
         'xau-rsi-vwap': 'NATIVE', 'donchian-scalper': 'NATIVE', 'ema3': 'NATIVE', 'usdjpy-breakout-nyc': 'NY1100', 'usdjpy-breakout-daily': 'BUC2100'}
COM = {'USTEC': 0.0, 'XAUUSD': 6.0, 'USDJPY': 5.0}            # FTMO commission per lot round trip (measured; US100 0)
POINT = {'USTEC': 0.01, 'XAUUSD': 0.001, 'USDJPY': 0.001}      # bar spread unit of the bins
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
CF = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
# grid (PLAN pass B)
STOPS = [('orig', 0)] + [('pct', x) for x in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0)] + [('datr', x) for x in (0.25, 0.5, 1.0, 1.5)]
TGTS = [-1.0, 0.0, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0]   # -1 = original target, 0 = none
BES = [0.0, 0.5, 1.0]
TRAILS = ['none', 'R1', 'R1.5', 'dATR0.5', 'dATR1', 'chand3', 'EMA20m15', 'EMA50m15']
STARTS = [0.0, 0.5, 1.0]
EXITS = ['orig', 'hold']


def bars(sym):
    if sym == 'USTEC': a = np.fromfile(CF / 'CalyxOOS/US100_hyb2020_m1.bin', dtype=DT)
    elif sym == 'USDJPY': a = np.fromfile(CF / 'CalyxFTMO2/USDJPY_m1.bin', dtype=DT)
    else:
        f = np.fromfile(CF / 'CalyxFTMO2/XAUUSD_m1.bin', dtype=DT); d = np.fromfile(CF / 'CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=DT)
        a = np.concatenate([f[f['t'] < D21[0]], d[(d['t'] >= D21[0]) & (d['t'] < D21[1])], f[f['t'] >= D21[1]]])
    a = a[(a['t'] >= T0 - 40 * 86400) & (a['t'] < T1 + 10 * 86400)]
    return a


def indicators(a):
    t = a['t']; o, h, l, c = a['o'], a['h'], a['l'], a['c']; n = len(t)
    def resample(sec):
        k = t // sec; idx = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; hh = np.maximum.reduceat(h, idx); ll = np.minimum.reduceat(l, idx); cc = c[np.r_[idx[1:] - 1, n - 1]]
        return k, idx, hh, ll, cc
    def atr_prev(sec, per):                         # ATR of COMPLETED periods, aligned to every M1 bar
        k, idx, hh, ll, cc = resample(sec); pc = np.r_[cc[0], cc[:-1]]; tr = np.maximum(hh, pc) - np.minimum(ll, pc); at = np.zeros(len(tr)); a_ = tr[0]
        for i in range(len(tr)): a_ = tr[i] if i == 0 else a_ + (tr[i] - a_) / per; at[i] = a_
        grp = np.repeat(np.arange(len(idx)), np.diff(np.r_[idx, n])); prev = np.r_[at[0], at[:-1]]; return prev[grp]
    def ema_prev(sec, per):
        k, idx, hh, ll, cc = resample(sec); e = np.zeros(len(cc)); al = 2 / (per + 1); v = cc[0]
        for i in range(len(cc)): v = cc[i] if i == 0 else v + al * (cc[i] - v); e[i] = v
        grp = np.repeat(np.arange(len(idx)), np.diff(np.r_[idx, n])); prev = np.r_[e[0], e[:-1]]; return prev[grp]
    return dict(datr=atr_prev(86400, 14), h1atr=atr_prev(3600, 14), ema20=ema_prev(900, 20), ema50=ema_prev(900, 50))


TRIPLE = {'USTEC': 4, 'XAUUSD': 2, 'USDJPY': 2}   # weekday (Mon 0) of the night charged x3: Friday for indices, Wednesday for metals / FX


def units(op, cl, tri):
    """swap units of the UTC midnights crossed: weekday night 1, the triple night 3, Saturday / Sunday nights 0 (and Friday for FX / metals)"""
    u = 0
    for d in range(int(op // 86400), int(cl // 86400)):
        wd = (d + 3) % 7
        u += 3 if wd == tri else 1 if wd <= 3 else 0
    return u


def nights(op, cl): return units(op, cl, TRIPLE_CUR[0])


TRIPLE_CUR = [2]


def eu_dst(ts):
    y = datetime.fromtimestamp(ts, UTC).year
    a = max(datetime(y, 3, d, 1, tzinfo=UTC) for d in range(25, 32) if datetime(y, 3, d).weekday() == 6); b = max(datetime(y, 10, d, 1, tzinfo=UTC) for d in range(25, 32) if datetime(y, 10, d).weekday() == 6)
    return a.timestamp() <= ts < b.timestamp()


def next_local(op, zone, minutes):
    """first epoch after op at local clock `minutes` (New York or Bucharest)"""
    for k in range(0, 4):
        d = (datetime.fromtimestamp(op, UTC) + timedelta(days=k - 1)).date()
        if zone == 'NY': e = W.ny_epoch(d, minutes)
        else:
            g = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp()) + minutes * 60; e = g - (3 if eu_dst(g - 3 * 3600) else 2) * 3600
        if e > op: return e
    return op + 86400


def trades(key):
    """native positions (FTMO feed; gold 2021-01-04..2021-10-01 from the Dukascopy run) -> dict of arrays"""
    P = [dict(p, src='main') for p in BD.positions(key) if not (SYM[key] == 'XAUUSD' and D21[0] <= p['op'] < D21[1])]
    if SYM[key] == 'XAUUSD': P += [dict(p, src='d21') for p in BD.positions(key + '-D21') if D21[0] <= p['op'] < D21[1]]
    P = sorted([p for p in P if T0 <= p['op'] < T1], key=lambda p: p['op']); med = np.median([v for v in (BD.ppl(p) for p in P) if v and v > 0])
    cls = W.sym_class(SYM[key]); out = defaultdict(list); swr = defaultdict(lambda: [0.0, 0]); TRIPLE_CUR[0] = TRIPLE[SYM[key]]
    for p in P:
        cl = max(x[0] for x in p['exits']); n = nights(p['op'], cl)
        if n: swr[p['side']][0] += p['swap'] / p['vol']; swr[p['side']][1] += n
    for p in P:
        if p['sl'] <= 0 or W.in_flat(p['op'], cls): continue
        v = BD.ppl(p); v = v if v and v > 0 and abs(v / med - 1) < 0.5 else med
        cl = max(x[0] for x in p['exits']); last = p['exits'][-1]; how = 'sl' if last[4].startswith('sl') else 'tp' if last[4].startswith('tp') else 'ea'
        ff = W.first_flat(p['op'], p['op'] + 40 * 86400, cls) or (p['op'] + 40 * 86400); ny = (datetime.fromtimestamp(p['op'], UTC) - timedelta(hours=4 if W.ny_dst(datetime.fromtimestamp(p['op'], UTC)) else 5)).date()
        te = {'NY955': W.ny_epoch(ny, 955), 'UTC90': p['op'] - p['op'] % 86400 + 90 * 60, 'NATIVE': cl if how == 'ea' else 2 ** 40,
              'NY1100': next_local(p['op'], 'NY', 660), 'BUC2100': next_local(p['op'], 'BUC', 1260)}[TEXIT[key]]
        moved = (how == 'sl' and abs(last[1] - p['sl']) > 1e-6 * p['fill']) or (how == 'tp' and abs(last[1] - p['tp']) > 1e-6 * p['fill'])   # exit at a moved stop / target
        gross = sum(x[2] * (x[1] - p['fill']) * p['side'] for x in p['exits']) * v / p['vol']
        ncut = W.first_flat(p['op'], cl, cls)
        out['op'].append(p['op']); out['side'].append(p['side']); out['fill'].append(p['fill']); out['sl'].append(p['sl']); out['tp'].append(p['tp']); out['v'].append(v)
        out['cl'].append(cl); out['how'].append(how); out['moved'].append(moved); out['texit'].append(te); out['flat'].append(ff); out['native_cut'].append(ncut or 0)
        out['native_R'].append((gross - COM[SYM[key]] + p['swap'] / p['vol']) / (abs(p['fill'] - p['sl']) * v)); out['src'].append(p['src'])
    sw = {s: (swr[s][0] / swr[s][1] if swr[s][1] else 0.0) for s in (1, -1)}
    return {k: np.array(v) for k, v in out.items()}, sw


import numba as nb  # noqa: E402


@nb.njit(cache=True)
def replay(bt, bo, bh, bl, bsp, datr, h1atr, e20, e50, op, side, fill, sl0, tp0, v, texit, flat, mask, onepos, com, swl, sws,
           smode, sval, tgt, be, trail, start, exitm, tri, outR, outX, outC):
    n = len(op); last = -1; nb_ = len(bt)
    for j in range(n):
        outR[j] = np.nan; outX[j] = 0; outC[j] = 0.0
        if not mask[j]: continue
        if onepos and op[j] < last: continue
        i = np.searchsorted(bt, op[j] - op[j] % 60, 'left')
        if i >= nb_: continue
        s = side[j]; f = fill[j]
        if smode == 0: sd = abs(f - sl0[j])
        elif smode == 1: sd = sval / 100.0 * f
        else: sd = sval * datr[i]
        if sd <= 0: continue
        stop = f - s * sd
        if tgt < 0: tp = tp0[j]
        elif tgt == 0: tp = 0.0
        else: tp = f + s * tgt * sd
        tcap = flat[j]
        if exitm == 0 and texit[j] < tcap: tcap = texit[j]
        best = f; px = 0.0; xt = 0; k = i + 1; spx = 0.0
        # entry bar: MT5 1-minute-OHLC path (close >= open: O-L-H-C, else O-H-L-C); only the path after the fill point is checked (stop before target)
        sp = bsp[i]; off = 0.0 if s > 0 else sp
        p0 = bo[i] + off; p3 = bt[i] * 0.0 + (0.0)
        if bo[i] <= 0: p0 = p0
        cc = 0.0
        pts = np.empty(4)
        # close of the entry bar is not stored; use the next bar open as its close proxy
        c_ = bo[i + 1] if i + 1 < nb_ else bo[i]
        if c_ >= bo[i]: pts[0] = bo[i]; pts[1] = bl[i]; pts[2] = bh[i]; pts[3] = c_
        else: pts[0] = bo[i]; pts[1] = bh[i]; pts[2] = bl[i]; pts[3] = c_
        for q in range(4): pts[q] += off
        seg = -1
        if op[j] % 60 == 0: seg = 0; cur = pts[0]
        else:
            for q in range(3):
                a_ = pts[q]; b_ = pts[q + 1]
                if min(a_, b_) - 1e-9 <= f <= max(a_, b_) + 1e-9: seg = q; break
            cur = f
        if seg < 0:                                        # fill outside the bar range (gap): conservative stop-only check
            if (s > 0 and bl[i] + off <= stop) or (s < 0 and bh[i] + off >= stop): px = stop; xt = bt[i] + 59; spx = sp; k = nb_
        else:
            for q in range(seg + 1, 4):
                lo_ = min(cur, pts[q]); hi_ = max(cur, pts[q])
                if (s > 0 and lo_ <= stop) or (s < 0 and hi_ >= stop): px = stop; xt = bt[i] + 59; spx = sp; k = nb_; break
                if tp > 0 and ((s > 0 and hi_ >= tp) or (s < 0 and lo_ <= tp)): px = tp; xt = bt[i] + 59; spx = sp; k = nb_; break
                cur = pts[q]
        while k < nb_:
            t = bt[k]; sp = bsp[k]
            if s > 0: o, h, l = bo[k], bh[k], bl[k]
            else: o, h, l = bo[k] + sp, bh[k] + sp, bl[k] + sp
            if t >= tcap: px = o; xt = t; spx = sp; break
            if s > 0:
                if o <= stop: px = o; xt = t; spx = sp; break
                if tp > 0 and o >= tp: px = o; xt = t; spx = sp; break
                if l <= stop: px = stop; xt = t; spx = sp; break
                if tp > 0 and h >= tp: px = tp; xt = t; spx = sp; break
                if h > best: best = h
                fav = best - f
            else:
                if o >= stop: px = o; xt = t; spx = sp; break
                if tp > 0 and o <= tp: px = o; xt = t; spx = sp; break
                if h >= stop: px = stop; xt = t; spx = sp; break
                if tp > 0 and l <= tp: px = tp; xt = t; spx = sp; break
                if l < best: best = l
                fav = f - best
            if be > 0 and fav >= be * sd:
                if s > 0 and stop < f: stop = f
                if s < 0 and stop > f: stop = f
            if trail > 0 and fav >= start * sd:
                if trail == 1: c = best - s * sd
                elif trail == 2: c = best - s * 1.5 * sd
                elif trail == 3: c = best - s * 0.5 * datr[k]
                elif trail == 4: c = best - s * datr[k]
                elif trail == 5: c = best - s * 3.0 * h1atr[k]
                elif trail == 6: c = e20[k]
                else: c = e50[k]
                if s > 0 and c > stop and c < bl[k]: stop = c
                if s < 0 and c < stop and c > bh[k] + sp: stop = c
            k += 1
        if xt == 0: continue
        ngt = 0
        for dd in range(op[j] // 86400, xt // 86400):
            wd = (dd + 3) % 7
            if wd == tri: ngt += 3
            elif wd <= 3: ngt += 1
        sw = (swl if s > 0 else sws) * ngt
        outR[j] = ((px - f) * s * v[j] - com + sw) / (sd * v[j]); outX[j] = xt; outC[j] = (com + abs(spx) * v[j]) / (sd * v[j]); last = xt


def cfg_list():
    out = []
    for si, ti, bi, ri, sti, ei in itertools.product(range(len(STOPS)), range(len(TGTS)), range(len(BES)), range(len(TRAILS)), range(len(STARTS)), range(len(EXITS))):
        if ri == 0 and sti: continue
        out.append((si, ti, bi, ri, sti, ei))
    return out


def label(c):
    si, ti, bi, ri, sti, ei = c; st = STOPS[si]
    s = 'stop orig' if st[0] == 'orig' else f'stop {st[1]}%' if st[0] == 'pct' else f'stop {st[1]}xdATR'
    t = {-1.0: 'target orig', 0.0: 'no target'}.get(TGTS[ti], f'target {TGTS[ti]}R')
    return f"{s} | {t} | BE {'off' if not BES[bi] else str(BES[bi]) + 'R'} | trail {TRAILS[ri]}{'' if not ri else ' from +' + str(STARTS[sti]) + 'R'} | exit {EXITS[ei]}"


def load_prep(key):
    z = np.load(H / 'prep' / f'{key}.npz', allow_pickle=True); return {k: z[k] for k in z.files}


def run_cfg(P, c, mask):
    si, ti, bi, ri, sti, ei = c; st = STOPS[si]; n = len(P['op']); R = np.empty(n); X = np.zeros(n, np.int64); C = np.zeros(n)
    replay(P['bt'], P['bo'], P['bh'], P['bl'], P['bsp'], P['datr'], P['h1atr'], P['ema20'], P['ema50'], P['op'], P['side'], P['fill'], P['sl'], P['tp'], P['v'],
           P['texit'], P['flat'], mask, bool(P['onepos']), float(P['com']), float(P['swl']), float(P['sws']),
           {'orig': 0, 'pct': 1, 'datr': 2}[st[0]], float(st[1]), TGTS[ti], BES[bi], ri, STARTS[sti], ei, int(P['tri']), R, X, C)
    return R, X, C


def metrics(R, op, a, b):
    m = (op >= a) & (op < b) & ~np.isnan(R); r = R[m]
    if len(r) == 0: return dict(trades=0, R=0.0, PF=0.0, DD=0.0, RDD=0.0, win=0.0)
    e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)); gl = -r[r < 0].sum()
    return dict(trades=int(len(r)), R=round(float(r.sum()), 2), PF=round(float(r[r > 0].sum() / gl), 3) if gl > 0 else 99.0, DD=round(dd, 2),
                RDD=round(float(r.sum()) / dd, 3) if dd > 0 else 99.0, win=round(100 * float((r > 0).mean()), 1))


def prep(keys=None):
    (H / 'prep').mkdir(exist_ok=True); info = json.loads((H / 'PREP.json').read_text()) if (H / 'PREP.json').exists() else {}
    cache = {}
    for key in (keys or KEYS):
        T, sw = trades(key); sym = SYM[key]
        if sym not in cache: a = bars(sym); cache[sym] = (a, indicators(a))
        a, ind = cache[sym]
        ov = bool(np.any(T['op'][1:] < np.maximum.accumulate(T['cl'])[:-1]))
        sp = a['s'] * POINT[sym]; ncut = 0
        for j in np.nonzero(T['native_cut'] > 0)[0]:          # profile weekend / holiday flat on the native trade: close at the bar open at the flat time
            q = np.searchsorted(a['t'], T['native_cut'][j], 'left'); s_ = T['side'][j]; px = a['o'][q] + (sp[q] if s_ < 0 else 0.0)
            ngt = nights(T['op'][j], T['native_cut'][j]); sw_ = (sw[1] if s_ > 0 else sw[-1]) * ngt
            T['native_R'][j] = ((px - T['fill'][j]) * s_ * T['v'][j] - COM[sym] + sw_) / (abs(T['fill'][j] - T['sl'][j]) * T['v'][j]); ncut += 1
        np.savez(H / 'prep' / f'{key}.npz', bt=a['t'].astype(np.int64), bo=a['o'], bh=a['h'], bl=a['l'], bsp=a['s'] * POINT[sym], **ind,
                 op=T['op'].astype(np.int64), side=T['side'].astype(np.float64), fill=T['fill'], sl=T['sl'], tp=T['tp'], v=T['v'], cl=T['cl'].astype(np.int64),
                 texit=T['texit'].astype(np.int64), flat=T['flat'].astype(np.int64), how=T['how'], moved=T['moved'], native_R=T['native_R'], src=T['src'],
                 native_cut=T['native_cut'].astype(np.int64), onepos=not ov, com=COM[sym], swl=sw[1], sws=sw[-1], tri=TRIPLE[sym])
        info[key] = dict(trades=len(T['op']), overlapping_native=ov, swap_per_lot_night=sw, exits={h: int((T['how'] == h).sum()) for h in ('sl', 'tp', 'ea')},
                         trailed_or_be=int(T['moved'].sum()), weekend_flat_cut=ncut, native_R=round(float(T['native_R'].sum()), 1))
        print(key, info[key], flush=True)
    (H / 'PREP.json').write_text(json.dumps(info, indent=1))


def parity(keys=None):
    out = json.loads((H / 'PARITY.json').read_text()) if (H / 'PARITY.json').exists() else {}
    for key in (keys or KEYS):
        P = load_prep(key); mask = np.ones(len(P['op']), np.bool_); P2 = dict(P, onepos=False)
        R, X, C = run_cfg(P2, (0, 0, 0, 0, 0, 0), mask)
        clean = (~P['moved']) & (P['native_cut'] == 0)
        nat = P['native_R']; d = np.abs(R - nat)
        ok = clean & ~np.isnan(R); within = float((d[ok] < 0.05).mean()); tot_r, tot_n = float(np.nansum(R[ok])), float(nat[ok].sum())
        out[key] = dict(clean_trades=int(ok.sum()), within_0_05R_pct=round(100 * within, 1), replay_R=round(tot_r, 2), native_R=round(tot_n, 2),
                        total_diff_pct=round(100 * (tot_r / tot_n - 1), 2) if tot_n else None, all_native_R=round(float(nat.sum()), 1),
                        PASS=bool(within >= 0.95 and (abs(tot_r - tot_n) <= 0.05 * abs(tot_n) or abs(tot_r - tot_n) < 1.0)))
        print(key, out[key], flush=True)
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1))


def native_metrics(P, mask):
    """raw = native result (weekend-flat cut applied by the replay is NOT applied to native; native_R already reflects the native exit)"""
    R = np.where(mask, P['native_R'], np.nan)
    if P['onepos']: pass
    return R


def score(rows, raw_dev_n):
    el = [k for k, m in rows.items() if m['trades'] >= 0.5 * raw_dev_n and m['PF'] >= 1.10 and m['R'] > 0]
    if not el: return {}
    pf = sorted(el, key=lambda k: rows[k]['PF']); rd = sorted(el, key=lambda k: rows[k]['RDD'])
    rk = {k: (pf.index(k) + rd.index(k)) / 2 for k in el}; return rk


def neighbours(c, cset):
    out = []; dims = [len(STOPS), len(TGTS), len(BES), len(TRAILS), len(STARTS), len(EXITS)]
    for d in range(6):
        for dlt in (-1, 1):
            x = list(c); x[d] += dlt
            if not (0 <= x[d] < dims[d]): continue
            if x[3] == 0: x[4] = 0
            if d == 4 and c[3] == 0: continue
            x = tuple(x)
            if x in cset and x != c: out.append(x)
    return out


def masks(P):
    op = P['op']; n = len(op); wd = np.array([datetime.fromtimestamp(t, UTC).weekday() for t in op]); mins = (op % 86400) // 60
    dev = (op >= T0) & (op < TV); med = np.median(mins[dev]); out = {'all': np.ones(n, np.bool_)}
    out['long only'] = P['side'] > 0; out['short only'] = P['side'] < 0
    for d, nm in enumerate(['Mon', 'Tue', 'Wed', 'Thu', 'Fri']): out[f'no {nm}'] = wd != d
    if (mins[dev] != med).any(): out['first half of entry times'] = mins <= med; out['second half of entry times'] = mins > med
    return out


def search(only):
    (H / 'search').mkdir(exist_ok=True); cfgs = cfg_list(); cset = set(cfgs)
    for key in KEYS:
        if only and key not in only: continue
        P = load_prep(key); op = P['op']; res = dict(key=key)
        # pass A on native results (one position rule needs no change: native already respects it)
        M = masks(P); rawR = P['native_R']; A = {}
        for nm, m in M.items(): A[nm] = {per: metrics(np.where(m, rawR, np.nan), op, a, b) for per, (a, b) in dict(dev=(T0, TV), val=(TV, TO), oos=(TO, T1)).items()}
        raw = A['all']; res['raw'] = raw; res['passA'] = A
        rk = score({k: v['dev'] for k, v in A.items()}, raw['dev']['trades']); pickA = min(rk, key=lambda k: -rk[k]) if rk else 'all'
        # structure kept only if it ALSO beats raw dev R/DD
        if pickA != 'all' and A[pickA]['dev']['RDD'] <= raw['dev']['RDD']: pickA = 'all'
        res['passA_pick'] = pickA; mask = M[pickA]
        # pass B grid
        dev_rows, ledgers = {}, {}
        for c in cfgs:
            R, X, C = run_cfg(P, c, mask); dev_rows[c] = metrics(R, op, T0, TV); ledgers[c] = R.astype(np.float32)
        rk = score(dev_rows, raw['dev']['trades']); ranked = sorted(rk, key=lambda k: -rk[k])
        plateau = []
        for c in ranked:
            nb_ = neighbours(c, cset); pr = [dev_rows[n]['R'] > 0 for n in nb_]; pfs = [dev_rows[n]['PF'] for n in nb_]
            if nb_ and np.mean(pr) >= 0.70 and np.median(pfs) >= 1.05: plateau.append((c, round(float(np.mean(pr)), 2)))
            if len(plateau) == 3: break
        fins = []
        full = {}
        for c, pl in plateau:
            R, X, C = run_cfg(P, c, mask); full[c] = (R, X, C)
            fins.append(dict(cfg=list(c), label=label(c), plateau=pl, dev=dev_rows[c], val=metrics(R, op, TV, TO)))
        good = [f for f in fins if f['val']['R'] > 0 and f['val']['RDD'] > raw['val']['RDD']]
        pick = max(good, key=lambda f: f['val']['RDD']) if good else None
        res.update(eligible=len(rk), configs=len(cfgs), finalists=fins, verdict='IMPROVED_AT_VALIDATION' if pick else 'NO_IMPROVEMENT_AT_VALIDATION', pick=pick)
        res['top10_dev'] = [dict(cfg=list(c), label=label(c), dev=dev_rows[c]) for c in ranked[:10]]
        # diagnostic OOS (after the decision) for finalists + raw
        for f in fins: R, X, C = full[tuple(f['cfg'])]; f['oos'] = metrics(R, op, TO, T1); f['all'] = metrics(R, op, T0, T1)
        res['raw_all'] = metrics(np.where(mask if pickA != 'all' else M['all'], rawR, np.nan), op, T0, T1)
        # save ledgers for gates / graphs: raw, finalists, top-500 dev (walk-forward)
        top = ranked[:500]
        np.savez_compressed(H / 'search' / f'{key}.npz', op=op, raw=rawR, mask=mask, cfgs=np.array(top), R=np.array([ledgers[c] for c in top], np.float32),
                            fin=np.array([f['cfg'] for f in fins]) if fins else np.zeros((0, 6)), finR=np.array([full[tuple(f['cfg'])][0] for f in fins]) if fins else np.zeros((0, len(op))),
                            finC=np.array([full[tuple(f['cfg'])][2] for f in fins]) if fins else np.zeros((0, len(op))))
        (H / 'search' / f'{key}.json').write_text(json.dumps(res, indent=1, default=str))
        print(key, 'raw', raw, 'passA', pickA, 'verdict', res['verdict'], 'pick', pick and pick['label'], flush=True)


def gates(keys=None):
    out = json.loads((H / 'GATES.json').read_text()) if (H / 'GATES.json').exists() else {}
    for key in (keys or KEYS):
        res = json.loads((H / 'search' / f'{key}.json').read_text()); z = np.load(H / 'search' / f'{key}.npz'); op = z['op']; g = dict(verdict=res['verdict'])
        cfgs = [tuple(int(x) for x in c) for c in z['cfgs']]; cset = set(cfgs); pre = op < TO
        led = {c: [(int(e), float(r)) for e, r in zip(op[pre], z['R'][i][pre]) if not math.isnan(r)] for i, c in enumerate(cfgs)}
        nbs = {c: neighbours(c, cset) for c in cfgs}
        g['walk_forward'] = RB.walk_forward(led, nbs, RB.rolling_folds(T0, TO, 1095, 365)) if cfgs else None
        if res['pick']:
            i = [list(map(int, f)) for f in z['fin']].index(res['pick']['cfg']); R = z['finR'][i]; C = z['finC'][i]; m = ~np.isnan(R)
            mc = RB.three_monte_carlo(list(R[m])); g['mc'] = dict(resample_red=mc['resample']['red_pct'], randomize_red=mc['randomize']['both']['red_pct'],
                                                              reshuffle_worse=mc['reshuffle']['real_drawdown_worse_than_pct'])
            g['cost'] = RB.cost_stress(list(R[m]), list(C[m]))
            g['dsr_note'] = f"selected from {res['configs']} exit configs"
        out[key] = g; print(key, json.dumps(g, default=str)[:600], flush=True)
    (H / 'GATES.json').write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    {'prep': prep, 'parity': parity, 'gates': gates, 'search': search}[sys.argv[1]](sys.argv[2:] or None)
