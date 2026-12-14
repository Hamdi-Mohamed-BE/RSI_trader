"""2026-12-14 owner: the new Best 1-Step profile with and without the guard, one continuous $100k account at 0.5% of the CURRENT balance per trade (both versions),
2021-10-07 -> 2026-10-06, no withdrawals. Same frozen engines as guard_a.py (guard = f1_profile.Profile.limits with the FTMO install
settings: floor buffer off, best-day cap 4.5%, daily reserve 2.5%, 7 entries / 3 losses a day; no guard = margin only).
The account keeps trading after an FTMO 1-Step limit touch (3% daily from the Prague-midnight balance or the 10% trailing floor);
every touch is recorded. In-sample replay, not a forecast. Writes CURVES.json.
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" """
import json, math, shutil, sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; AFD = H.parent / 'Best 1-Step Audit Fixes 2026-12-11'
sys.path.insert(0, str(AFD)); import guard_a as GA   # noqa: E402

STREAMS = {'CURRENT': 'C:\\Users\\hama101\\Desktop\\geek\\ai trader\\AAA EAs\\BM Trading Robust Sets 2026-08-04\\Best 1-Step Audit Fixes 2026-12-11\\INPUTS-A13.json', 'DION': 'C:\\Users\\hama101\\Desktop\\geek\\ai trader\\AAA EAs\\BM Trading Robust Sets 2026-08-04\\Best 1-Step Nasdaq DI ON 2026-12-14\\INPUTS-A13_ON.json', 'N4': 'C:\\Users\\hama101\\Desktop\\geek\\ai trader\\AAA EAs\\BM Trading Robust Sets 2026-08-04\\Best 1-Step Add Candidates 2026-12-14\\INPUTS-FN4.json', 'N5V': 'C:\\Users\\hama101\\Desktop\\geek\\ai trader\\AAA EAs\\BM Trading Robust Sets 2026-08-04\\Best 1-Step Add Candidates 2026-12-14\\INPUTS-FN5V.json', 'N8': 'C:\\Users\\hama101\\Desktop\\geek\\ai trader\\AAA EAs\\BM Trading Robust Sets 2026-08-04\\Best 1-Step Add Candidates 2026-12-14\\INPUTS-FN8.json'}
CASES = [(n, gd) for n in (sys.argv[1:] or list(STREAMS)) for gd in (True, False)]
# owner 2026-12-14: BOTH versions risk 0.5% of the CURRENT balance (guard caps 4.5x total / 3x per symbol scale with it);
# FTMO firm limits (3% daily, 10% trailing) stay % of the 100k account size.
OLD = "m.cap_now = m.C * r; lot, requested = L.guard_lots(m.eq, row['unit_risk'], spec, min(m.cap_now, m.eq * r))"
NEW = "m.cap_now = m.balance * r; lot, requested = L.guard_lots(m.balance, row['unit_risk'], spec, m.cap_now)"
OLD2 = "lot = requested = unguarded_lots(m.eq, row['unit_risk'], spec, r)"
NEW2 = "lot = requested = unguarded_lots(m.balance, row['unit_risk'], spec, r)"


def main():
    for k, p in STREAMS.items():                                           # engine reads INPUTS-<name>.json from its H folder
        dst = H / f'INPUTS-{k}.json'
        if Path(p).resolve() != dst.resolve() and not dst.exists(): shutil.copyfile(p, dst)
    GA.H = H; g = GA.G(); S, F1 = g.engines(); F1.FLOOR_BUFFER = -1.0; Cmp = S.C; P = Cmp.P; E = Cmp.E
    for n in STREAMS: g.STREAMS[n] = Path(STREAMS[n]); S.CANDIDATES[n] = dict(label=n, guard=True, risks=('0.50',), members=None)
    Base = g.make_funded(S, F1, 'REINSTALL'); out = {}
    import inspect, textwrap
    src = textwrap.dedent(inspect.getsource(Cmp.open_position)); assert src.count(OLD) == 1 and src.count(OLD2) == 1
    exec(src.replace(OLD, NEW).replace(OLD2, NEW2), Cmp.__dict__)   # current-balance sizing in the shared engine
    for name, guard in CASES:
        class Cont(Base):
            def __init__(self, *a, **kw): super().__init__(*a, **kw); self.touch = []; self.dseries = {}
            def check(self, t):                                            # guard = FTMO funded: rewards withdrawn every 14 days (re-based); no guard = continuous compounding account
                if self.guard: Base.check(self, t)
            def reject_reason(self, row, t, risk, margin):                 # no guard = broker margin only (Funded1S would apply the guard either way)
                return Base.reject_reason(self, row, t, risk, margin) if self.guard else Cmp.unguarded_reject(self, row, t, margin)
            def observe(self, t):
                Base.observe(self, t)
                d = E.day_of(t).isoformat(); wd = getattr(self, 'withdrawn', 0.0); x = self.dseries.setdefault(d, dict(min_eq=self.eq + wd, eq=self.eq + wd, bal=self.balance + wd, wd=wd))
                x['min_eq'] = min(x['min_eq'], self.eq + wd); x['eq'] = self.eq + wd; x['bal'] = self.balance + wd; x['wd'] = wd   # totals include rewards already withdrawn
                if self.failed:
                    k = self.phases[1].get('hard_failure_kind', '?')
                    if not self.touch or self.touch[-1]['day'] != d: self.touch.append(dict(day=d, kind=k, equity=round(self.eq, 2), anchor=round(self.anchor, 2)))
                    self.failed = False
        data, plan, events, epochs = S.setup(name); r = S.RISKS['0.50']
        d0 = P.DATA_START; last = max(c['cl'] or c['op'] for c in data['candidates']); days = int((last - P.midnight(d0)) / 86400) + 2
        s = P.start_dict(d0, days); m = Cont(plan, name, s, guard, r)
        for t, kind, pr_, key, row, mark in P.window(events, epochs, P.midnight(d0), P.midnight(d0 + timedelta(days=days))):
            if kind == 0: m.day_reset(t)
            elif kind in (1, 4): m.closing(row, t)
            elif kind == 2: m.mark(row, mark, t)
            else: m.opening(row, t)
        m.observe(s['horizon_epoch'] - 1e-4)
        tr = m.trades; assert tr, 'no trades'
        rows = [dict(ea=x.get('ea') or x.get('candidate') or (x.get('row') or {}).get('ea'), op=x.get('op'), cl=x['cl'], net=round(x['net'], 2)) for x in tr]
        out[f'{name}-{"guard" if guard else "noguard"}'] = dict(name=name, guard=guard, start=d0.isoformat(), C=m.C, risk=r, trades=rows, days=m.dseries, touches=m.touch,
                                                                    end_balance=round(m.balance, 2), withdrawn=round(getattr(m, 'withdrawn', 0.0), 2), open_cash=round(sum(p['entry_cash'] for p in m.active.values()), 2),
                                                                    rejects={k: v for k, v in m.counts.items()} if hasattr(m, 'counts') else {})
        print(name, 'guard' if guard else 'noguard', len(rows), 'trades, end balance', round(m.balance, 2), 'touches', len(m.touch), flush=True)
    (H / f'CURVES-{"_".join(sys.argv[1:]) or "ALL"}.json').write_text(json.dumps(out, default=str), encoding='utf-8')


if __name__ == '__main__': main()
