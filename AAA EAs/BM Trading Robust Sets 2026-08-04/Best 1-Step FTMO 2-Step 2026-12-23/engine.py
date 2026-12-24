"""Trade-level FTMO 2-Step replay with an optional guard (2026-12-23). Stream = installed Best 1-Step 12 EAs (INPUTS-S_3WG.json, 2020-01-01 -> 2026-12-15),
events = entry (entry cost), 5-minute marks, close (net R incl. commission + swap). Account units: initial balance = 1.0; a trade risks f = r x balance at its entry
(installed guard sizes from ACCOUNT_BALANCE), P&L = f x R. FTMO 2-Step: phase 1 +10%, phase 2 +5%, >= 4 trading days (days with a closed trade) per phase,
breach when equity <= 0.90 (static) or <= day-start balance - 0.05 (Prague midnight); a phase passes when balance >= target and no position is open; the next
phase / funded account starts the next Prague day (funded 4 days after the pass). Funded: 80% split, fee refund with the first reward, reward every 30 days
(profit withdrawn, balance back to 1.0), until breach or horizon.
Guard (all entry checks use the initial risk of every open trade, i.e. as if every stop were hit at its entry stop):
  Ld  daily latch      no new entries for the rest of the day once equity <= day-start balance - Ld
  Dr  daily reserve    refuse an entry if day-start balance - (min(equity, balance - open risk) - new risk) > Dr
  Oc  open-risk cap    refuse if open risk + new risk > Oc x balance
  B   floor buffer     refuse if min(equity, balance - open risk) - new risk < 0.90 + B
  Hc  hard daily stop  close everything (at the current mark) once equity <= day-start balance - Hc; latch the day
  Hf  hard floor stop  close everything once equity <= 0.90 + Hf (challenge: account is then abandoned = lost; funded: keeps trading next day)
  Tg  target lock      challenge: close everything once equity >= target (and >= 4 trading days) -> phase passed
A value <= 0 switches a rule off. parity=1 = the daily-row engine's arithmetic (fixed size of the initial balance, phase passes at day end with positions carried)."""
import json
from pathlib import Path
import numpy as np
from numba import njit
H = Path(__file__).resolve().parent; B = H.parent
SRC = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'
REFUND = 540 * 1.16 / 1e5   # in units of the $100k initial balance
MAXP = 60


def load():
    import importlib.util
    s = importlib.util.spec_from_file_location('crb', B / 'Multi Firm Funded 2026-11-17/sim_crb.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)
    from datetime import date, timedelta
    D = json.loads(SRC.read_text(encoding='utf-8')); t1 = D['year_end_exclusive_epoch']
    d0 = date.fromisoformat(D['window'][0]); nd = (date.fromisoformat(D['window'][1]) - d0).days
    mids = np.array([M.prague_midnight(d0 + timedelta(days=i)) for i in range(nd + 1)])
    T, V, K, O = [], [], [], []
    for i, c in enumerate(D['candidates']):
        cl = c['cl'] if c['cl'] is not None else t1 - 1
        ur = c['unit_risk']; ec = c['entry_unit_cost']; R = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / ur
        T.append(c['op']); V.append(ec / ur); K.append(0); O.append(i)
        for mk in c['marks']:
            if mk[0] >= cl: break
            T.append(mk[0]); V.append((mk[1] + ec) / ur); K.append(1); O.append(i)
        T.append(cl); V.append(R); K.append(2); O.append(i)
    o = np.argsort(np.array(T), kind='stable'); T = np.array(T)[o]; V = np.array(V)[o]; K = np.array(K, np.int8)[o]; O = np.array(O, np.int64)[o]
    day = np.searchsorted(mids, T, 'right') - 1; sec = T - mids[day]
    opday = np.full(len(D['candidates']), -1, np.int64); opday[O[K == 0]] = day[K == 0]
    return dict(day=day.astype(np.int64), sec=sec.astype(np.float64), occ=O, kind=K, val=V.astype(np.float64), ntr=len(D['candidates']), nd=nd, opday=opday, mids=mids,
                cands=D['candidates'])


@njit(cache=True)
def run(day, occ, kind, val, ntr, i0, d0, horizon, mode, p, out_pay):
    """mode 0 = challenge (returns status 1 pass / 2 lost / 0 open, days), mode 1 = funded (returns breach day or -1, payout count; payouts in out_pay)."""
    r, Ld, Dr, Oc, Bf, Hc, Hf, Tg, parity = p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8]
    f = np.zeros(ntr); cur = np.zeros(ntr); st = np.zeros(ntr, np.int8)   # st 0 unseen, 1 open, 2 closed/skipped
    act = np.empty(64, np.int64); na = 0
    bal = 1.0; flt = 0.0; anchor = 1.0; cd = d0; latch = False; ph = 0; nd = 0; closed_today = False
    tgt0 = 0.10; tgt1 = 0.05; wait_until = d0; npay = 0; nxt = d0 + 30; refund = True; fund_day0 = d0
    if mode == 1: nxt = d0 + 30
    dend = d0 + horizon
    for j in range(i0, len(day)):
        d = day[j]
        if d >= dend: break
        if d != cd:
            # day-end of cd (and any empty days in between)
            if closed_today: nd += 1
            closed_today = False
            if mode == 0 and parity > 0:
                if bal - 1.0 >= (tgt0 if ph == 0 else tgt1) - 1e-12 and nd >= 4:
                    ph += 1; bal = 1.0; nd = 0
                    if ph == 2: return 1, cd - d0 + 1
            if mode == 1:
                for dd in range(cd, d):
                    if dd + 1 >= nxt:
                        if bal > 1.0 + 1e-12 and npay < out_pay.shape[0]:
                            out_pay[npay, 0] = dd + 1 - d0; out_pay[npay, 1] = 0.8 * (bal - 1.0) + (REFUND if refund else 0.0); refund = False; npay += 1; bal = 1.0
                        nxt = dd + 1 + 30
            cd = d; anchor = bal; latch = False
        o = occ[j]; k = kind[j]; v = val[j]
        if k == 0:
            if st[o] != 0: continue
            ok = d >= wait_until
            if ok and parity == 0:
                if mode == 0 and bal - 1.0 >= (tgt0 if ph == 0 else tgt1) - 1e-12: ok = False      # target reached: wait to be flat
            fn = r * (1.0 if parity > 0 else bal)
            if ok and parity == 0:
                orisk = 0.0
                for q in range(na): orisk += f[act[q]]
                eq = bal + flt; proj = min(eq, bal - orisk) - fn
                if latch: ok = False
                elif Dr > 0 and anchor - proj > Dr + 1e-12: ok = False
                elif Oc > 0 and orisk + fn > Oc * bal + 1e-12: ok = False
                elif Bf > 0 and proj < 0.90 + Bf - 1e-12: ok = False
            if not ok or na >= 64:
                st[o] = 2; continue
            st[o] = 1; f[o] = fn; cur[o] = v; flt += fn * v; act[na] = o; na += 1
        else:
            if st[o] != 1: continue
            flt += f[o] * (v - cur[o]); cur[o] = v
            if k == 2:
                bal += f[o] * v; flt -= f[o] * v; st[o] = 2; closed_today = True
                for q in range(na):
                    if act[q] == o: act[q] = act[na - 1]; na -= 1; break
        eq = bal + flt
        if eq <= 0.90 + 1e-12 or eq <= anchor - 0.05 + 1e-12:
            if mode == 0: return 2, d - d0 + 1
            return -(d - d0 + 1), npay
        hard = (Hc > 0 and eq <= anchor - Hc + 1e-12) or (Hf > 0 and eq <= 0.90 + Hf + 1e-12)
        lock = mode == 0 and Tg > 0 and parity == 0 and eq - 1.0 >= (tgt0 if ph == 0 else tgt1) - 1e-12 and (nd + (1 if (closed_today or na > 0) else 0)) >= 4
        if (hard or lock) and na > 0:
            for q in range(na):
                a = act[q]; bal += f[a] * cur[a]; st[a] = 2
            na = 0; flt = 0.0; closed_today = True; latch = True
            if mode == 0 and hard and Hf > 0 and bal <= 0.90 + Hf + 1e-12: return 2, d - d0 + 1
        if mode == 0 and parity == 0 and na == 0 and bal - 1.0 >= (tgt0 if ph == 0 else tgt1) - 1e-12 and (nd + (1 if closed_today else 0)) >= 4:
            ph += 1; bal = 1.0; flt = 0.0; nd = 0; closed_today = False; wait_until = d + 1; anchor = 1.0
            if ph == 2: return 1, d - d0 + 1
    if mode == 0: return 0, horizon
    return -1, npay
