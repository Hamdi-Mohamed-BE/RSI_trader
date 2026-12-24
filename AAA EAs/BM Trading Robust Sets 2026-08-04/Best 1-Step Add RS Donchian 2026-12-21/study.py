"""2026-12-21 owner: "13 EAs (with Relative Strength) with the new guard for challange and funded phases and new gold EAs changes - show me it's results in full".
CURRS = the current build BEST1STEP-20261221-DONCHIAN-12EA (stream S_3WG of Best 1-Step Add Donchian 2026-12-21: Donchian instead of 3 Way Gold, Gold Breakout QL
Together as installed) + Relative Strength (USTEC M1 vs US500, lane from Best 1-Step 13 Since 2019 2026-12-15 INPUTS-F13S, native runs of the no-guard package),
in BOTH phases. Guard = FTMO 1-Step guard as installed (0.5% of current balance, 2.5% open risk), engine / window / seeds of Best 1-Step USDJPY Replace 2026-12-21
(2020-01-01 -> 2026-12-15, $100k). Funded = 30-day payout cycle (owner rule 2026-12-21; Best 1-Step Payout 30 Days 2026-12-21/study.py job). CUR = reference.
One-path curve: one continuous account from 2020-01-01, guard (rewards every 30 days) vs no guard (no withdrawals), FTMO limit touches recorded, as Audit Fixes curves.py.
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with matplotlib python "<this>" stream | sims | curves | table"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'; PAY = B / 'Best 1-Step Payout 30 Days 2026-12-21'
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
Y = load('sym', B / 'Best 1-Step By Symbol 2026-12-21/study.py'); REP = Y.M


def stream():
    base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']
    rs = [c for c in json.loads((B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] == 'rel-strength' and c['op'] >= t0]
    x = sorted(base['candidates'] + rs, key=lambda c: (c['op'], c['ea'])); out = dict(CUR=Y.stats(base['candidates'])[0], CURRS=Y.stats(x)[0], RS=Y.stats(rs)[0])
    for n, v in (('CURRS', x), ('CURRSNG', x), ('CURNG', base['candidates']), ('CUR', base['candidates'])): (H / f'INPUTS-{n}.json').write_text(json.dumps(dict(base, candidates=v, _note=base['_note'] + f'; {n}'), separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); [print(k, json.dumps({q: w for q, w in out[k].items() if q != 'by_ea'})) for k in ('CUR', 'RS', 'CURRS')]


def job(j):
    kind, name = j
    if kind == 'fu':
        P = load('pay', PAY / 'study.py'); P.H = H; P.SRC[name] = H / f'INPUTS-{name}.json'; return P.job(name)
    SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); F1.main(name, '0.50'); return j


def curves():
    P = load('pay', PAY / 'study.py'); SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; out = {}
    for name, guard in (('CURRS', True), ('CURRS', False), ('CUR', True), ('CUR', False)):
        SM.STREAM[name] = name; g, S, F1 = SM.engines(name); Cmp = S.C; Pm = Cmp.P; E = Cmp.E; Pm.FIRST_AFTER = P.CYCLE
        g.make_funded = SM.patch(g, g.make_funded, [('timedelta(days=14)', f'timedelta(days={P.CYCLE})')]); Base = g.make_funded(S, F1, 'REINSTALL')

        class Cont(Base):
            def __init__(self, *a, **kw): super().__init__(*a, **kw); self.touch = []; self.dseries = {}
            def check(self, t):
                if self.guard: Base.check(self, t)
            def reject_reason(self, row, t, risk, margin):
                return Base.reject_reason(self, row, t, risk, margin) if self.guard else Cmp.unguarded_reject(self, row, t, margin)
            def observe(self, t):
                Base.observe(self, t)
                d = E.day_of(t).isoformat(); wd = getattr(self, 'withdrawn', 0.0); x = self.dseries.setdefault(d, dict(min_eq=self.eq + wd, eq=self.eq + wd, bal=self.balance + wd, wd=wd))
                x['min_eq'] = min(x['min_eq'], self.eq + wd); x['eq'] = self.eq + wd; x['bal'] = self.balance + wd; x['wd'] = wd
                if self.failed:
                    k = self.phases[1].get('hard_failure_kind', '?')
                    if not self.touch or self.touch[-1]['day'] != d: self.touch.append(dict(day=d, kind=k, equity=round(self.eq, 2)))
                    self.failed = False
        data, plan, events, epochs = S.setup(name); r = S.RISKS['0.50']
        d0 = Pm.DATA_START; last = max(c['cl'] or c['op'] for c in data['candidates']); days = int((last - Pm.midnight(d0)) / 86400) + 2
        s = Pm.start_dict(d0, days); m = Cont(plan, name, s, guard, r)
        for t, kind, pr_, key, row, mark in Pm.window(events, epochs, Pm.midnight(d0), Pm.midnight(d0 + timedelta(days=days))):
            if kind == 0: m.day_reset(t)
            elif kind in (1, 4): m.closing(row, t)
            elif kind == 2: m.mark(row, mark, t)
            else: m.opening(row, t)
        m.observe(s['horizon_epoch'] - 1e-4)
        k = f'{name}-{"guard" if guard else "noguard"}'
        out[k] = dict(start=d0.isoformat(), trades=len(m.trades), end_balance=round(m.balance, 2), withdrawn=round(getattr(m, 'withdrawn', 0.0), 2), payouts=len(getattr(m, 'payouts', [])),
                      touches=m.touch, days=m.dseries, net_by_ea={})
        for x in m.trades:
            ea = x.get('ea') or (x.get('row') or {}).get('ea'); out[k]['net_by_ea'][ea] = round(out[k]['net_by_ea'].get(ea, 0) + x['net'], 2)
        print(k, len(m.trades), 'trades end', round(m.balance), 'withdrawn', round(getattr(m, 'withdrawn', 0.0)), 'payouts', len(getattr(m, 'payouts', [])), 'touches', len(m.touch), flush=True)
    (H / 'CURVES.json').write_text(json.dumps(out, default=str), encoding='utf-8')


JOBS = [('ch', 'CURRS'), ('ch', 'CURRSNG'), ('fu', 'CURRS')]   # CUR funded (30-day) runs in Best 1-Step Payout 30 Days

if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'stream': stream()
    elif a == 'curves': curves()
    elif a == 'sims':
        with ProcessPoolExecutor(4) as ex:
            for j in ex.map(job, JOBS): print('finished', j, flush=True)
        print('ALL DONE', flush=True)
