"""US100 overnight / weekend holding + trailing-stop replay (RULES.md, frozen first). Entries from the since-2019 native MT5 runs; exits replayed
on Exness USTEC M1 bid bars. Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" [parity|screen]"""
import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numba as nb
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
STREAM = B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json'
BARS = B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy'
EAS = {'overnight-bias-orb': ('ONB', 930), 'twin-mom': ('MOM', 950), 'viewer-ndq-nx': ('NEB', 955), 'rel-strength': ('RS', 958),
       'us100-selective-orb-v3': ('SEL', 955)}                      # flat time = New York minute of the day
SWAP_LONG = 6.204          # index points per night per unit (Exness spec -620.4 points x 0.01), short 0; Friday x3
SPR_FALLBACK = 1.3         # bar spread 0 (most 2025-26 bars) -> 2025 median
CAP_DAYS = 10
SEG = [('dev', '2019-07-16', '2023-12-15'), ('val', '2023-12-15', '2024-12-15'), ('oos', '2024-12-15', '2026-12-15')]


def _nth_sun(y, m, n):
    d = datetime(y, m, 1, tzinfo=timezone.utc)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))


def ny_offset(t):
    off = np.full(len(t), -5 * 3600, np.int64); yrs = np.array([datetime.fromtimestamp(int(x), timezone.utc).year for x in t[::20000]] + [2026])
    for y in range(int(yrs.min()), int(yrs.max()) + 1):
        a = int((_nth_sun(y, 3, 2) + timedelta(hours=7)).timestamp()); b = int((_nth_sun(y, 11, 1) + timedelta(hours=6)).timestamp())
        off[(t >= a) & (t < b)] = -4 * 3600
    return off


class Bars:
    def __init__(self):
        m = np.load(BARS); self.t = m[:, 0].astype(np.int64); self.o, self.h, self.l, self.c = (m[:, k].copy() for k in (1, 2, 3, 4))
        s = m[:, 6] * 0.01; s[s <= 0] = SPR_FALLBACK; self.s = s
        loc = self.t + ny_offset(self.t); self.nyday = loc // 86400; self.nymin = ((loc % 86400) // 60).astype(np.int64)
        self.nydow = ((self.nyday + 3) % 7).astype(np.int64)            # 0 = Monday ... 4 = Friday
        gap = np.zeros(len(self.t), np.int64); gap[:-1] = self.t[1:] - self.t[:-1]; gap[-1] = 10 ** 9; self.gap_after = gap


@nb.njit(cache=True)
def sim(t, o, h, l, c, s, nyday, nymin, nydow, gap_after, j0, side, entry, sl0, tp, r1, flat, hold, be, trail, cap_t, stop_t):
    """Returns (exit index, exit price, reason): 1 stop, 2 target, 3 flat, 4 cap, 5 replaced, 6 end of data, 7 weekend / break (ON)."""
    sl = sl0; best = entry; d0 = nyday[j0]; n = len(t)
    for j in range(j0, n):
        if t[j] >= stop_t: return j, (o[j] if side > 0 else o[j] + s[j]), 5
        if t[j] >= cap_t: return j, (o[j] if side > 0 else o[j] + s[j]), 4
        if hold == 0 and (nyday[j] > d0 or nymin[j] >= flat): return j, (o[j] if side > 0 else o[j] + s[j]), 3
        if hold == 1 and nydow[j] == 4 and nymin[j] >= flat: return j, (o[j] if side > 0 else o[j] + s[j]), 3
        if side > 0:
            if l[j] <= sl: return j, (o[j] if o[j] < sl else sl), 1
            if tp > 0 and h[j] >= tp: return j, (o[j] if o[j] > tp else tp), 2
            if h[j] > best: best = h[j]
            if be and best - entry >= r1 and sl < entry: sl = entry
            if trail > 0 and best - entry >= r1 and best - trail * r1 > sl: sl = best - trail * r1
        else:
            ah, al, ao = h[j] + s[j], l[j] + s[j], o[j] + s[j]
            if ah >= sl: return j, (ao if ao > sl else sl), 1
            if tp > 0 and al <= tp: return j, (ao if ao < tp else tp), 2
            if al < best: best = al
            if be and entry - best >= r1 and sl > entry: sl = entry
            if trail > 0 and entry - best >= r1 and best + trail * r1 < sl: sl = best + trail * r1
        if hold == 1 and gap_after[j] > 6 * 3600: return j, (c[j] if side > 0 else c[j] + s[j]), 7   # ON: flat before any break > 6 h
    return n - 1, (c[n - 1] if side > 0 else c[n - 1] + s[n - 1]), 6


def nights(a, b):
    """Swap nights between UTC epochs a < b: each 00:00 UTC crossing charges the day it leaves; Friday x3, Sat / Sun 0."""
    n = 0; d = datetime.fromtimestamp(a, timezone.utc).date() + timedelta(days=1); e = datetime.fromtimestamp(b, timezone.utc).date()
    while d <= e:
        wd = (d - timedelta(days=1)).weekday(); n += 3 if wd == 4 else (1 if wd < 4 else 0); d += timedelta(days=1)
    return n


def trades(ea):
    c = [x for x in json.loads(STREAM.read_text(encoding='utf-8'))['candidates'] if x['ea'] == ea]
    return sorted(c, key=lambda x: x['op'])


def run(Bz, ea, hold, mgmt, carry):
    """mgmt: dict(be=bool, trail=float R, notp=bool). Returns list of closed trades with R."""
    _, flat = EAS[ea]; out = []; cur = None; T = trades(ea)
    def close(x, stop_t):
        j0 = int(np.searchsorted(Bz.t, x['op'], 'right'))
        if j0 >= len(Bz.t): return None
        side = 1 if x['side'] == 'Long' else -1; r1 = x['unit_risk']; tp = 0.0 if (mgmt['notp'] or not x['tp']) else float(x['tp'])
        j, px, why = sim(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, j0, side, x['open_price'], x['sl'], tp, r1, flat,
                         hold, mgmt['be'], mgmt['trail'], x['op'] + CAP_DAYS * 86400, stop_t)
        cl = int(Bz.t[j]) if why != 7 else int(Bz.t[j]) + 60
        nt = nights(x['op'], cl) if side > 0 else 0
        r = ((px - x['open_price']) * side + x['unit_commission'] - SWAP_LONG * nt) / r1
        return dict(op=x['op'], cl=cl, side=side, R=r, why=why, nights=nt)
    for i, x in enumerate(T):
        if cur is not None and cur['cl'] > x['op']:
            if carry == 'SKIP': continue
            cur = close(cur['_x'], x['op']); out[-1] = dict(cur, _x=out[-1]['_x'])
        y = close(x, 2 ** 62)
        if y is None: continue
        y['_x'] = x; out.append(y); cur = y
    return out


def stats(rows, a=None, b=None):
    if a: ta, tb = (datetime.fromisoformat(v).replace(tzinfo=timezone.utc).timestamp() for v in (a, b)); rows = [r for r in rows if ta <= r['op'] < tb]
    if not rows: return dict(n=0, R=0.0)
    R = np.array([r['R'] for r in sorted(rows, key=lambda r: r['cl'])]); eq = np.cumsum(R); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
    span = ((datetime.fromisoformat(b).replace(tzinfo=timezone.utc).timestamp() if b else rows[-1]['op']) - (ta if a else rows[0]['op'])) / 86400
    w = R[R > 0].sum(); ls = -R[R <= 0].sum(); hold = np.mean([(r['cl'] - r['op']) / 3600 for r in rows])
    return dict(n=len(R), pm=round(len(R) / (span / 30.44), 2), pd=round(len(R) / (span / 30.44) / 21.7, 3), R=round(float(R.sum()), 1), PF=round(w / ls, 3) if ls else None,
                win=round(100 * float((R > 0).mean()), 1), dd=round(dd, 1), hold_h=round(float(hold), 1), nights=int(sum(r['nights'] for r in rows)),
                why={k: int(sum(1 for r in rows if r['why'] == k)) for k in range(1, 8) if any(r['why'] == k for r in rows)})


def parity(Bz):
    out = {}
    for ea in EAS:
        T = trades(ea); rows = run(Bz, ea, 0, dict(be=False, trail=0.0, notp=False), 'SKIP')
        nat = {x['op']: (x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk'] for x in T}
        d = np.array([r['R'] - nat[r['op']] for r in rows]); tn = sum(nat.values()); tr = sum(r['R'] for r in rows)
        out[ea] = dict(n=len(rows), native_n=len(T), within_005=round(100 * float((np.abs(d) < 0.05).mean()), 1), within_02=round(100 * float((np.abs(d) < 0.2).mean()), 1),
                       native_R=round(tn, 1), replay_R=round(tr, 1), diff_pct=round(100 * (tr - tn) / abs(tn), 1))
        print(EAS[ea][0], out[ea], flush=True)
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1)); return out


def variants(has_tp):
    M = [('AS', dict(be=False, trail=0.0, notp=False)), ('BE1', dict(be=True, trail=0.0, notp=False))] + \
        [(f'TR{str(k).replace(".", "")}', dict(be=False, trail=k, notp=False)) for k in (1.0, 1.5, 2.0, 3.0)]
    if has_tp: M += [('NOTP' + n[2:] if n != 'AS' else 'NOTP', dict(m, notp=True)) for n, m in M if n != 'BE1'] + [('NOTPBE1', dict(be=True, trail=0.0, notp=True))]
    for hold, hn in ((0, 'DAY'), (1, 'ON'), (2, 'WE')):
        for mn, m in M:
            for carry in (('SKIP',) if hold == 0 else ('SKIP', 'REPLACE')):
                yield f'{hn}_{mn}' + ('' if hold == 0 else '_' + carry), hold, m, carry


def screen(Bz):
    res = {}
    for ea, (short, _) in EAS.items():
        has_tp = any(x['tp'] for x in trades(ea)); res[short] = {}
        for name, hold, m, carry in variants(has_tp):
            rows = run(Bz, ea, hold, m, carry)
            res[short][name] = dict(all=stats(rows), **{k: stats(rows, a, b) for k, a, b in SEG})
        base = res[short]['DAY_AS']['all']; print(short, 'base', base['R'], base['dd'], flush=True)
    (H / 'SCREEN.json').write_text(json.dumps(res, indent=1)); return res


if __name__ == '__main__':
    Bz = Bars()
    if sys.argv[1] == 'parity': parity(Bz)
    else: screen(Bz)
