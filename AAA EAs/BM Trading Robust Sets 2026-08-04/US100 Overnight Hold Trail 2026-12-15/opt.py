"""Exit optimisation, PLAN.md (frozen first). Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" [run|pick]"""
import itertools, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numba as nb
import numpy as np

H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import engine as E
SEG = [('dev', '2019-07-16', '2023-12-15'), ('val', '2023-12-15', '2024-12-15'), ('oos', '2024-12-15', '2026-12-15')]
HOLDS = [('DAY', 0, 0, 0)] + [(f'ON{cap}{"R" if car else "S"}', 1, car, cap) for cap in (1, 3, 10) for car in (0, 1)]
HOLD_ORD = {'DAY': 0, 'ON1': 1, 'ON3': 2, 'ON10': 3}
TRAILS = [('none', 0, [0.0])] + [('R', 1, [0.5, 1, 1.5, 2, 3]), ('A15', 2, [1.5, 2, 3, 4, 6]), ('AH1', 3, [1, 1.5, 2, 3, 4])]
STARTS = [0.0, 0.5, 1.0, 2.0]
PROD_TP = {'overnight-bias-orb': 3.0, 'rel-strength': 1.0 / 0.6, 'us100-selective-orb-v3': 0.5}   # production target in R (MOM / NEB: none)


def atr(Bz, sec):
    k = Bz.t // sec; idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); end = np.r_[idx[1:], len(k)]
    hi = np.maximum.reduceat(Bz.h, idx); lo = np.minimum.reduceat(Bz.l, idx); cl = Bz.c[end - 1]
    tr = np.maximum(hi - lo, np.abs(hi - np.r_[cl[0], cl[:-1]]), ); tr = np.maximum(tr, np.abs(lo - np.r_[cl[0], cl[:-1]]))
    a = np.empty(len(tr)); a[0] = tr[0]
    for i in range(1, len(tr)): a[i] = a[i - 1] + (tr[i] - a[i - 1]) / 14.0
    grp = np.repeat(np.arange(len(idx)), end - idx); prev = grp - 1              # ATR of the last COMPLETED bar
    return np.where(prev >= 0, a[np.maximum(prev, 0)], a[0])


@nb.njit(cache=True)
def one(t, o, h, l, c, s, nyday, nymin, nydow, gap_after, a15, ah1, j0, side, entry, sl, tp, r1, flat, hold, cap_t, stop_t, be, tr_type, tr_k, tr_start):
    best = entry; d0 = nyday[j0]; n = len(t)
    for j in range(j0, n):
        ex = o[j] if side > 0 else o[j] + s[j]
        if t[j] >= stop_t: return j, ex, t[j]
        if hold == 1 and t[j] >= cap_t: return j, ex, t[j]
        if hold == 0 and (nyday[j] > d0 or nymin[j] >= flat): return j, ex, t[j]
        if hold == 1 and nydow[j] == 4 and nymin[j] >= flat: return j, ex, t[j]
        if side > 0:
            if l[j] <= sl: return j, (o[j] if o[j] < sl else sl), t[j]
            if tp > 0 and h[j] >= tp: return j, (o[j] if o[j] > tp else tp), t[j]
            if h[j] > best: best = h[j]
            mv = best - entry
        else:
            ah, al, ao = h[j] + s[j], l[j] + s[j], o[j] + s[j]
            if ah >= sl: return j, (ao if ao > sl else sl), t[j]
            if tp > 0 and al <= tp: return j, (ao if ao < tp else tp), t[j]
            if al < best: best = al
            mv = entry - best
        if be and mv >= r1: sl = max(sl, entry) if side > 0 else min(sl, entry)
        if tr_type > 0 and mv >= tr_start * r1:
            d = tr_k * r1 if tr_type == 1 else (tr_k * a15[j] if tr_type == 2 else tr_k * ah1[j])
            if side > 0: sl = max(sl, best - d)
            else: sl = min(sl, best + d)
        if hold == 1 and gap_after[j] > 6 * 3600: return j, (c[j] if side > 0 else c[j] + s[j]), t[j] + 60
    return n - 1, (c[n - 1] if side > 0 else c[n - 1] + s[n - 1]), t[n - 1]


@nb.njit(cache=True)
def nights(a, b):
    n = 0
    for d in range(a // 86400 + 1, b // 86400 + 1):
        wd = (d - 1 + 3) % 7
        n += 3 if wd == 4 else (1 if wd < 4 else 0)
    return n


@nb.njit(cache=True)
def run_ea(t, o, h, l, c, s, nyday, nymin, nydow, gap_after, a15, ah1, OP, J0, SIDE, ENT, SL, PTP, R1, COMM, flat, hold, carry, cap_days,
           tgt_mode, tgt_r, be, tr_type, tr_k, tr_start, swl):
    m = len(J0); R = np.full(m, np.nan); CL = np.zeros(m, np.int64); cur = -1
    for i in range(m):
        if J0[i] >= len(t): continue
        if cur >= 0 and CL[cur] > OP[i]:
            if carry == 0: continue
            k = cur
            tp = PTP[k] if tgt_mode == 0 else (0.0 if tgt_mode == 1 else ENT[k] + SIDE[k] * tgt_r * R1[k])
            j, px, cl = one(t, o, h, l, c, s, nyday, nymin, nydow, gap_after, a15, ah1, J0[k], SIDE[k], ENT[k], SL[k], tp, R1[k], flat, hold,
                            OP[k] + cap_days * 86400, OP[i], be, tr_type, tr_k, tr_start)
            nt = nights(OP[k], cl) if SIDE[k] > 0 else 0
            R[k] = ((px - ENT[k]) * SIDE[k] + COMM[k] - swl * nt) / R1[k]; CL[k] = cl
        tp = PTP[i] if tgt_mode == 0 else (0.0 if tgt_mode == 1 else ENT[i] + SIDE[i] * tgt_r * R1[i])
        j, px, cl = one(t, o, h, l, c, s, nyday, nymin, nydow, gap_after, a15, ah1, J0[i], SIDE[i], ENT[i], SL[i], tp, R1[i], flat, hold,
                        OP[i] + cap_days * 86400, 2 ** 62, be, tr_type, tr_k, tr_start)
        nt = nights(OP[i], cl) if SIDE[i] > 0 else 0
        R[i] = ((px - ENT[i]) * SIDE[i] + COMM[i] - swl * nt) / R1[i]; CL[i] = cl; cur = i
    return R, CL


def configs(ea):
    tg = sorted({1.0, 1.5, 2.0, 3.0, 5.0} | ({PROD_TP[ea]} if ea in PROD_TP else set())) + [None]   # None = no target
    out = []
    for (hn, hold, car, cap), ti, be, (tn, tt, ks), si in itertools.product(HOLDS, range(len(tg)), (0, 1), TRAILS, range(len(STARTS))):
        if tt == 0 and si: continue
        for ki, k in enumerate(ks):
            tr = tg[ti]; prod_t = ea in PROD_TP and tr is not None and abs(tr - PROD_TP[ea]) < 1e-9
            out.append(dict(hold=hn, hold_i=HOLD_ORD[hn.rstrip('SR')] if hn != 'DAY' else 0, carry=car, cap=cap, h=hold, tgt=('none' if tr is None else f'{tr:g}R'),
                            tgt_i=ti, tgt_mode=(0 if prod_t else (1 if tr is None else 2)), tgt_r=(tr or 0.0), be=be, trail=tn, tr_type=tt, k=k, k_i=ki,
                            start=STARTS[si] if tt else 0.0, start_i=si if tt else 0))
    return out


def stats(R, OP, CL, a, b):
    ta, tb = (datetime.fromisoformat(v).replace(tzinfo=timezone.utc).timestamp() for v in (a, b))
    k = (~np.isnan(R)) & (OP >= ta) & (OP < tb); r = R[k][np.argsort(CL[k])]
    if not len(r): return dict(n=0, R=0.0, dd=0.0, score=0.0)
    eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)); mo = (tb - ta) / 86400 / 30.44
    w, ls = r[r > 0].sum(), -r[r <= 0].sum()
    return dict(n=int(len(r)), pm=round(len(r) / mo, 2), pd=round(len(r) / mo / 21.7, 3), R=round(float(eq[-1]), 2), PF=round(float(w / ls), 3) if ls else None,
                win=round(100 * float((r > 0).mean()), 1), dd=round(dd, 2), score=round(float(eq[-1]) / dd, 3) if dd > 0 else 0.0)


def run():
    Bz = E.Bars(); a15, ah1 = atr(Bz, 900), atr(Bz, 3600); res = {}
    for ea, (short, flat) in E.EAS.items():
        T = E.trades(ea); J0 = np.searchsorted(Bz.t, [x['op'] for x in T], 'right').astype(np.int64)
        SIDE = np.array([1 if x['side'] == 'Long' else -1 for x in T], np.int64); ENT = np.array([x['open_price'] for x in T]); SL = np.array([x['sl'] for x in T])
        R1 = np.abs(ENT - SL); V = np.array([x['unit_risk'] for x in T]) / R1; COMM = np.array([x['unit_commission'] for x in T]) / V
        PTP = np.array([float(x['tp'] or 0.0) for x in T]); OPx = np.array([x['op'] for x in T], np.int64)
        C = configs(ea); rows = []
        for i, cf in enumerate(C):
            R, CL = run_ea(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, a15, ah1, OPx, J0, SIDE, ENT, SL, PTP, R1, COMM,
                           flat, cf['h'], cf['carry'], cf['cap'], cf['tgt_mode'], cf['tgt_r'], cf['be'], cf['tr_type'], float(cf['k']), cf['start'], E.SWAP_LONG)
            rows.append(dict(cf, **{n: stats(R, OPx, CL, a, b) for n, a, b in SEG}))
        res[short] = rows; print(short, len(rows), 'configs', flush=True)
    (H / 'OPT.json').write_text(json.dumps(res, separators=(',', ':')))


KEYS = ('hold', 'carry', 'tgt_i', 'be', 'tr_type', 'k_i', 'start_i')
ORD = {'tgt_i', 'k_i', 'start_i'}


def key(r): return (r['hold_i'], r['carry'], r['tgt_i'], r['be'], r['tr_type'], r['k_i'], r['start_i'])


def neighbours(r, idx):
    base = key(r); out = []
    for f, v in enumerate(base):
        cands = [v - 1, v + 1] if f in (0, 2, 5, 6) else ([1 - v] if f in (1, 3) else [x for x in range(4) if x != v])
        for c in cands:
            k = base[:f] + (c,) + base[f + 1:]
            if f == 0 and (c == 0) != (v == 0): k = k[:1] + (0,) + k[2:] if c == 0 else k   # DAY has no carry
            if k in idx: out.append(idx[k])
    return out


def pick():
    res = json.loads((H / 'OPT.json').read_text()); out = {}
    for short, rows in res.items():
        idx = {key(r): r for r in rows}; prod = next(r for r in rows if r['hold'] == 'DAY' and r['be'] == 0 and r['tr_type'] == 0 and
                                                    (r['tgt_mode'] == 0 if short in ('ONB', 'RS', 'SEL') else r['tgt'] == 'none'))
        nmin = 0.7 * prod['dev']['n']; ok = []
        for r in rows:
            if r['dev']['n'] < nmin or r['dev']['R'] <= 0: continue
            nb_ = neighbours(r, idx); sc = [x['dev']['score'] for x in nb_]
            if not sc: continue
            pl_med = float(np.median(sc)); pl_pos = float(np.mean([x['dev']['R'] > 0 for x in nb_]))
            ok.append((r['dev']['score'], pl_med >= 0.8 * r['dev']['score'] and pl_pos >= 0.7, pl_med, pl_pos, len(nb_), r))
        ok.sort(key=lambda x: -x[0]); out[short] = dict(production=prod)
        for label, filt in (('best', lambda r: True), ('best_overnight', lambda r: r['hold'] != 'DAY')):
            c = next((x for x in ok if x[1] and filt(x[5])), None)
            if c is None: out[short][label] = None; continue
            r = c[5]; gate = r['val']['R'] > 0 and r['val']['score'] >= prod['val']['score']
            out[short][label] = dict(r, plateau_median=round(c[2], 3), plateau_pos=round(c[3], 2), n_neighbours=c[4], val_pass=gate,
                                     rank_dev=[x[5] for x in ok].index(r) + 1)
        out[short]['top_dev_unfiltered'] = [dict(x[5], plateau_ok=x[1]) for x in ok[:5]]
    (H / 'PICK.json').write_text(json.dumps(out, indent=1))
    for short, d in out.items():
        print(f'\n== {short}')
        for lab in ('production', 'best', 'best_overnight'):
            r = d[lab]
            if r is None: print(f'  {lab:15s} none eligible'); continue
            desc = f"{r['hold']} tgt {r['tgt']} BE{r['be']} {r['trail']} k{r['k']} start{r['start']}R"
            print(f"  {lab:15s} {desc:38s} " + ' | '.join(f"{n} n{r[n]['n']} {r[n]['pm']}/mo R{r[n]['R']:+.1f} DD{r[n]['dd']:.1f} R/DD{r[n]['score']:.2f}" for n in ('dev', 'val', 'oos'))
                  + (f"  VAL {'PASS' if r.get('val_pass') else 'FAIL'} rank{r.get('rank_dev')}" if lab != 'production' else ''))


if __name__ == '__main__': run() if sys.argv[1] == 'run' else pick()
