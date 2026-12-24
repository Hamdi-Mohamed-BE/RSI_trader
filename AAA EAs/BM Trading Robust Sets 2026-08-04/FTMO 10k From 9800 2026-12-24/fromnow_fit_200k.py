"""2026-12-24 owner: "show me same for a 100k account" (NEW $100k FTMO 1-Step bought now, starting at $100,000).
Based on the 9,800 version: = fromnow.py (same start state: $9,800, highest EOD $10,000 assumed, 30-day first
reward, dates from Mon 2026-12-28) with the guard switched between the OLD installed rules (CUR) and the NEW active rules (NEW_US2: shrink-to-fit, no 3 s refusal, best day 4.9%,
USTEC symbol cap 2%) using the guard replacement of Guard Fit Instead Of Block 2026-12-24/full3y.py. In-sample replay, every weekday start 2020-01-01 -> 2025-12-15."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('fp', B / 'Best 1-Step Last Week 2026-12-20/fullpath.py'); FP = importlib.util.module_from_spec(spec); spec.loader.exec_module(FP)
FP.SRC = B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; FP.SIM_START = date(2020, 1, 1)
s3 = importlib.util.spec_from_file_location('f3src', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); T3 = Path(s3.origin).read_text(encoding='utf-8')
ns = {}; exec(T3.split('OLD = """')[0].split('import json')[0], ns)   # docstring only
OLD = T3.split('OLD = """')[1].split('"""')[0]; NEW = T3.split('NEW = """')[1].split('"""')[0]
VARS = {'CUR': (False, True, 0.045, False), 'NEW_US2': (True, False, 0.049, True)}
src = "def phase(" + Path(spec.origin).read_text(encoding='utf-8').split("def one(args):")[0].split("def phase(")[1]
for a, b in [("def phase(C, guard, t0, funded, t_end):", "def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None, cycle=14):"),
             ("bal = float(C); hwm = float(C); anchor = float(C);", "bal = float(bal0 if bal0 else C); hwm = float(hwm0 if hwm0 else C); anchor = bal;"),
             ("cycle_ok_from = t0 + 14 * 86400", "cycle_ok_from = t0 + cycle * 86400"), (OLD, NEW)]:
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__); phase = FP.phase
YEAR = 365 * 86400


def one(args):
    d, v = args
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = VARS[v]
    t0 = FP.pts(d); ch = phase(200000, True, t0, False, t0 + YEAR)
    out = dict(start=d.isoformat(), v=v, challenge=ch['status'])
    if ch['status'] == 'passed':
        pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; fd = pd_ + timedelta(days=FP.HANDOVER_DAYS)
        fu = phase(200000, True, FP.pts(fd), True, FP.pts(fd) + YEAR, cycle=30); out.update(funded=fu['status'], payout=fu['payout'])
        if fu['status'] == 'paid': out['payout_days'] = (FP.pday(fu['t']) - d).days + 1
    return out


def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None


if __name__ == '__main__':
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(6) as ex: res = list(ex.map(one, [(d, v) for v in VARS for d in starts], chunksize=30))
    MON = date(2026, 12, 28); summ = {}
    for v in VARS:
        for seg, (a, z) in (('all', ('2020', '2026')), ('2020-2023', ('2020', '2024')), ('2024-2025', ('2024', '2026'))):
            r = [x for x in res if x['v'] == v and a <= x['start'] < z]; n = len(r)
            ps = [x['pass_days'] for x in r if x['challenge'] == 'passed']; pay = [x for x in r if x.get('funded') == 'paid']
            s = dict(starts=n, pass_pct=round(len(ps) / n * 100, 1), lost_pct=round(sum(x['challenge'] == 'breach' for x in r) / n * 100, 1),
                     pass_days=[q(ps, p) for p in (.25, .5, .75)], payout_pct=round(len(pay) / n * 100, 1),
                     payout_days=[q([x['payout_days'] for x in pay], p) for p in (.25, .5, .75)], payout_usd=[q([x['payout'] for x in pay], p) for p in (.25, .5, .75)],
                     payout_mean=round(sum(x['payout'] for x in pay) / max(1, len(pay)), 2))
            s['pass_dates'] = [str(MON + timedelta(days=x - 1)) for x in s['pass_days']]; s['payout_dates'] = [str(MON + timedelta(days=x - 1)) for x in s['payout_days']]
            summ[f'{v} | {seg}'] = s; print(f'{v} | {seg}', json.dumps(s), flush=True)
    (H / 'FROMNOW_FIT_200K.json').write_text(json.dumps(dict(summary=summ, runs=res), indent=1), encoding='utf-8'); print('saved')
