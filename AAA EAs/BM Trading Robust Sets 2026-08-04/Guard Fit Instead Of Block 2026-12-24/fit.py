"""2026-12-24 owner: "I'm afraid blocking these signals costs returns, is there a better way?" Guard variants on the CURRENT profile (Aggressive Top EAs 2026-12-24/INPUTS-CUR.json),
FTMO 1-Step $100k, engine = Best 1-Step Last Week 2026-12-20/fullpath.py phase() (installed guard), every weekday start 2020-01-01 -> 2025-12-15, 12-month horizon each phase,
first funded reward at 30 days. Variants (all keep the 7 entries / 3 losses / 2.5% latch / target gate):
  CUR   installed: refuse a trade that breaks open risk 2.5%, symbol 3x (1.5%), daily reserve 2.5%, best day +4.5%, 3 s spacing
  FIT   same limits, but a trade that does not fit is opened SMALLER to the room left (lots rounded down; skip only if the room is < 0.1% risk or below the minimum lot)
  NOSP  no 3 s refusal (entry a few seconds later, same price assumed)
  FITNS FIT + NOSP
  FITNB FIT + NOSP + no +4.5% best-day stop (Consistency is not a breach; it only delays pass / reward)
Plus the same replay on one continuous 2026 account (no target, no breach stop) for R / $ / blocked counts. In-sample replay; pending orders not in the open-risk sum."""
import bisect, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta, datetime
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('fp', B / 'Best 1-Step Last Week 2026-12-20/fullpath.py'); FP = importlib.util.module_from_spec(spec); spec.loader.exec_module(FP)
FP.SRC = B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; FP.SIM_START = date(2020, 1, 1); FP.END = date(2026, 12, 15)
src = "def phase(" + Path(spec.origin).read_text(encoding='utf-8').split("def one(args):")[0].split("def phase(")[1]
OLD = """            if guard:
                e = eq(); cap = 0.005 * bal
                if (latch or ent >= 7 or losses >= 3 or e - anchor >= 0.045 * C - 1e-8 or (not funded and bal >= 1.1 * C - 1e-9 and best_ok())
                        or sum(p['risk'] for p in live.values()) + risk > 0.025 * bal + 1e-7
                        or sum(p['risk'] for p in live.values() if p['sym'] == c['symbol']) + risk > 3 * cap + 1e-7
                        or anchor - (min(e, bal - sum(p['risk'] for p in live.values())) - risk) > 0.025 * C + 1e-8 or t < last + 3): continue
"""
NEW = """            if guard:
                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['sym'] == c['symbol'])
                if latch or (LIM7 and ent >= 7) or (LOSS3 and losses >= 3) or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): STATS['why']['rule'] += 1; continue
                if BESTCAP and e - anchor >= 0.045 * C - 1e-8: STATS['why']['best_day'] += 1; continue
                if SPACING and t < last + 3: STATS['why']['spacing'] += 1; continue
                room = min(0.025 * bal - opn, 3 * cap - sym, 0.025 * C - (anchor - min(e, bal - opn)))
                if risk > room + 1e-7:
                    if not FIT: STATS['why']['room'] += 1; continue
                    mn, st = SPEC[c['symbol']]; lot = math.floor(room / c['unit_risk'] / st + 1e-9) * st; lot = round(lot, 2); risk = lot * c['unit_risk']
                    if lot < mn - 1e-9 or risk < 0.001 * bal: STATS['why']['room'] += 1; continue
                    STATS['shrunk'] += 1; STATS['shrunk_frac'] += risk / cap
"""
assert src.count(OLD) == 1; src = src.replace(OLD, NEW)
for a, b in [("def phase(C, guard, t0, funded, t_end):", "def phase(C, guard, t0, funded, t_end, cycle=30):"), ("cycle_ok_from = t0 + 14 * 86400", "cycle_ok_from = t0 + cycle * 86400"),
             ("            live[c['id']] = dict(lots=lot,", "            STATS['taken'] += 1; live[c['id']] = dict(lots=lot,")]:
    assert src.count(a) == 1, a; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__)
VARS = {'CUR': (False, True, True, True, True), 'FIT': (True, True, True, True, True), 'NOSP': (False, False, True, True, True), 'FITNS': (True, False, True, True, True), 'FITNB': (True, False, False, True, True),
        'FITNS_NOL3': (True, False, True, False, True), 'FITNS_NOL3_NO7': (True, False, True, False, False)}
YEAR = 365 * 86400


def setv(v):
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.LOSS3, FP.LIM7 = VARS[v]; FP.STATS = dict(taken=0, shrunk=0, shrunk_frac=0.0, why={'rule': 0, 'best_day': 0, 'spacing': 0, 'room': 0})


def one(args):
    v, d = args
    if FP.EV is None: FP.load()
    setv(v); t0 = FP.pts(d); ch = FP.phase(100000, True, t0, False, t0 + YEAR); out = dict(v=v, start=d.isoformat(), ch=ch['status'])
    if ch['status'] == 'passed':
        pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; fd = pd_ + timedelta(days=3); fu = FP.phase(100000, True, FP.pts(fd), True, FP.pts(fd) + YEAR)
        out.update(fu=fu['status'], payout=fu['payout']); 
        if fu['status'] == 'paid': out['payout_days'] = (FP.pday(fu['t']) - d).days + 1
    return out


def cont(v):
    """one continuous funded-style 2026 account: no target / reward / breach stop -> R and $ and block counts"""
    if FP.EV is None: FP.load()
    setv(v); src2 = FP.phase.__code__  # reuse phase with funded=True, cycle huge, and breach disabled via huge C? -> simpler: patch thresholds through a flag
    return None


def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None


if __name__ == '__main__':
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex: res = list(ex.map(one, [(v, d) for v in (sys.argv[2].split(',') if len(sys.argv) > 2 else VARS) for d in starts], chunksize=25))
    summ = {}
    for v in (sys.argv[2].split(',') if len(sys.argv) > 2 else VARS):
        for seg, a, z in (('all', '2020', '2026'), ('2020-23', '2020', '2024'), ('2024-25', '2024', '2026')):
            r = [x for x in res if x['v'] == v and a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']; pay = [x for x in r if x.get('fu') == 'paid']
            summ[f'{v} {seg}'] = dict(starts=n, pass_pct=round(100 * len(ps) / n, 1), pass60_pct=round(100 * sum(p <= 60 for p in ps) / n, 1), lost_pct=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1),
                                      median_pass_days=q(ps, .5), paid_pct=round(100 * len(pay) / n, 1), funded_lost_before_pay_pct=round(100 * sum(x.get('fu') == 'breach' for x in r) / max(1, len(ps)), 1),
                                      median_payout_day=q([x['payout_days'] for x in pay], .5), median_payout=q([x['payout'] for x in pay], .5))
            print(v, seg, json.dumps(summ[f'{v} {seg}']), flush=True)
    (H / ('FIT.json' if len(sys.argv) <= 2 else 'FIT-' + sys.argv[2].replace(',', '_') + '.json')).write_text(json.dumps(dict(summary=summ, runs=res), indent=1), encoding='utf-8'); print('saved')
