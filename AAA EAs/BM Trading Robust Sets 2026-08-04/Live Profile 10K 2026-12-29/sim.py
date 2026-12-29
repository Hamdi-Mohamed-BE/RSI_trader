"""Live Profile 10K account engine (PLAN.md). Real account, no prop rules: risk % of closed balance to the initial stop, lots rounded down 0.01 (0.01 lot if <= 1.5x target),
total open risk cap, daily closed-loss entry stop, floating equity from 5-minute marks. Numba event loop; used by study.py for history paths and Monte Carlo."""
import numpy as np
from numba import njit

EXIT, ENTRY, MARK = 0, 1, 2


@njit(cache=True)
def run(ev_t, ev_k, ev_c, ev_v, ur, net, tier, cost, drop, scheme, start, cap, daystop, record, maxrisk=1e18, sym=None, symcap=1.0):
    """scheme: 0 FIX1 1 FIX2 2 FIX3 3 DDL 4 TIER 5 TIER_DDL 6 FIX05. Returns (final, max_eq_dd, min_eq, max_bal_dd, trades, skipped, max_lots, rec_t, rec_bal, rec_eq, pnl_c)."""
    n = ur.shape[0]; lots = np.zeros(n); fv = np.zeros(n); pnl_c = np.zeros(n); srisk = np.zeros(16)
    if sym is None: sym = np.zeros(n, np.int64)
    bal = start; peak_bal = start; peak_eq = start; fsum = 0.0; orisk = 0.0
    max_eq_dd = 0.0; max_bal_dd = 0.0; min_eq = start; day = -1; day_bal = start; day_pnl = 0.0; blocked = False
    trades = 0; skipped = 0; max_lots = 0.0; open_lots = 0.0
    m = ev_t.shape[0]; rec_t = np.zeros(m if record else 1, np.int64); rec_bal = np.zeros(m if record else 1); rec_eq = np.zeros(m if record else 1); ri = 0
    for i in range(m):
        t = ev_t[i]; k = ev_k[i]; c = ev_c[i]; d = t // 86400
        if d != day:
            day = d; day_bal = bal; day_pnl = 0.0; blocked = False
        if k == ENTRY:
            if drop[c] or blocked or bal <= 0:
                skipped += drop[c] == 0; continue
            dd = 1.0 - bal / peak_bal
            if scheme == 0: r = 0.01
            elif scheme == 1: r = 0.02
            elif scheme == 2: r = 0.03
            elif scheme == 3: r = 0.03 - 0.02 * min(dd / 0.15, 1.0)
            elif scheme == 6: r = 0.005
            elif scheme == 4: r = tier[c]
            else:
                r = tier[c] * (1.0 - (2.0 / 3.0) * min(dd / 0.15, 1.0))
                r = min(max(r, 0.01), 0.03)
            target = min(bal * r, maxrisk); room = min(cap * bal - orisk, symcap * bal - srisk[sym[c]])
            if room < target:
                if room >= 0.005 * bal: target = room
                else:
                    skipped += 1; continue
            lt = np.floor(target / ur[c] / 0.01 + 1e-9) * 0.01
            if lt < 0.01:
                if 0.01 * ur[c] <= 1.5 * target and 0.01 * ur[c] <= room: lt = 0.01
                else:
                    skipped += 1; continue
            lots[c] = lt; orisk += lt * ur[c]; srisk[sym[c]] += lt * ur[c]; fv[c] = 0.0; trades += 1; open_lots += lt
            if open_lots > max_lots: max_lots = open_lots
        elif k == EXIT:
            lt = lots[c]
            if lt == 0.0: continue
            p = lt * (net[c] - cost[c] * ur[c]); pnl_c[c] = p
            bal += p; day_pnl += p; orisk -= lt * ur[c]; srisk[sym[c]] -= lt * ur[c]; fsum -= lt * fv[c]; lots[c] = 0.0; fv[c] = 0.0; open_lots -= lt
            if bal > peak_bal: peak_bal = bal
            bd = 1.0 - bal / peak_bal
            if bd > max_bal_dd: max_bal_dd = bd
            if day_pnl <= -daystop * day_bal: blocked = True
        else:
            lt = lots[c]
            if lt == 0.0: continue
            fsum += lt * (ev_v[i] - fv[c]); fv[c] = ev_v[i]
        eq = bal + fsum
        if eq > peak_eq: peak_eq = eq
        ed = 1.0 - eq / peak_eq
        if ed > max_eq_dd: max_eq_dd = ed
        if eq < min_eq: min_eq = eq
        if record:
            rec_t[ri] = t; rec_bal[ri] = bal; rec_eq[ri] = eq; ri += 1
    return bal, max_eq_dd, min_eq, max_bal_dd, trades, skipped, max_lots, rec_t[:ri], rec_bal[:ri], rec_eq[:ri], pnl_c


def base_events(cands, mark_step=1):
    """Flat per-candidate event table (unsorted, grouped by candidate): t, kind, cand, value + slice offsets.
    Exit time is forced > entry time (a same-second close would otherwise sort before its own entry and leave the trade open forever)."""
    t = []; k = []; c = []; v = []; off = [0]
    for i, x in enumerate(cands):
        op = int(x['op']); cl = int(x['cl'] or (x['marks'][-1][0] if x['marks'] else op)); cl = max(cl, op + 1)
        t.append(op); k.append(ENTRY); c.append(i); v.append(0.0)
        for mt, mv in x['marks'][::mark_step]:
            if op < mt < cl: t.append(int(mt)); k.append(MARK); c.append(i); v.append(mv)
        t.append(cl); k.append(EXIT); c.append(i); v.append(0.0); off.append(len(t))
    return np.array(t, np.int64), np.array(k, np.int64), np.array(c, np.int64), np.array(v), np.array(off, np.int64)


def sort_events(t, k, c, v):
    o = np.lexsort((k, t)); return t[o], k[o], c[o], v[o]


def gather(base, idx, shift):
    """Events of candidate copies idx (base candidate index per copy) with time shifts; copy j gets candidate id j."""
    t, k, c, v, off = base; a = off[idx]; b = off[idx + 1]; ln = b - a
    pos = np.repeat(a - np.concatenate([[0], np.cumsum(ln)[:-1]]), ln) + np.arange(ln.sum())
    cj = np.repeat(np.arange(len(idx)), ln)
    return sort_events(t[pos] + np.repeat(shift, ln), k[pos], cj, v[pos])
