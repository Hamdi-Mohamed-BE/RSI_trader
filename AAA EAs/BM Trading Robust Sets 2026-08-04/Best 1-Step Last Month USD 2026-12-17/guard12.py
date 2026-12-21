"""Owner 2026-12-17: "run the last 12 months with and without guards and show me the diff".
One $100k account, entries 2025-12-15 -> 2026-12-15 (365 days), the profile stream (INPUTS-C13S = 12 EAs, weekend flat), 0.5% of the current balance.
Engine = the frozen FTMO 1-Step funded engine of Best 1-Step 13 Since 2019 2026-12-15/sims.py (INSTALLED guard: 0.5% of current balance, 2.5% total open risk,
3x per symbol, daily reserve / latch 2.5%, best-day cap 4.5%, 7 entries / 3 losses a day, margin, floor buffer OFF = Ready for FTMO), with NO reward withdrawals
(the whole year stays in the account, so it compares with the no-guard replay). FTMO 1-Step funded breach rules are checked (trailing 10% EOD, 3% daily).
G12 = guard ON, G12NG = no guard (only FTMO rules + margin, lots 0.5% of balance). Output GUARD12.json."""
import importlib.util, json, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('s13', S13 / 'sims.py'); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); M.H = H
import sys as _a
_kv = dict(x.split('=', 1) for x in _a.argv[1:] if '=' in x); _a.argv = [x for x in _a.argv if '=' not in x]
D0 = date.fromisoformat(_kv.get('start', '2025-12-15')); DAYS = int(_kv.get('days', 365))
out = {}
import sys as _s
NAMES = [a for a in _s.argv[1:] if a != 'trades'] or ['G12NG', 'G12']
for name in NAMES:
    M.STREAM[name] = name; g, S, F1 = M.engines(name); Cmp = S.C; P = Cmp.P; E = Cmp.E
    Base = g.make_funded(S, F1, 'REINSTALL'); guard = not name.endswith('NG')

    class Acct(Base):
        def check(self, t):
            if name.startswith('W'): return Base.check(self, t)           # W* = rewards withdrawn every 14 days (90% split), as a funded account
            return
        def reject_reason(self, row, t, risk, margin):
            if self.failed: return 'permanent_hard_failure'
            if guard: return Base.reject_reason(self, row, t, risk, margin)
            return None
    data, plan, events, epochs = S.setup(name); r = S.RISKS['0.50']
    s = P.start_dict(D0, DAYS); m = Acct(plan, name, s, True, r)
    rej = []
    orig_open = m.opening
    for t, kind, pr_, key, row, mark in P.window(events, epochs, P.midnight(D0), P.midnight(D0 + timedelta(days=DAYS))):
        if kind == 0: m.day_reset(t)
        elif kind in (1, 4): m.closing(row, t)
        elif kind == 2: m.mark(row, mark, t)
        else:
            n0 = len(m.active); c0 = dict(m.counts); m.opening(row, t)
            if len(m.active) == n0:
                why = [k for k in m.counts if m.counts[k] != c0.get(k, 0)]; rej.append(dict(t=t, ea=row.get('ea'), why=why))
    m.observe(s['horizon_epoch'] - 1e-4)
    tr = m.trades; days = defaultdict(float); eas = defaultdict(lambda: [0, 0.0])
    for x in tr: days[E.day_of(x['cl']).isoformat()] += x['net']; eas[x.get('ea', '?')][0] += 1; eas[x.get('ea', '?')][1] += x['net']
    open_cash = sum(p['entry_cash'] for p in m.active.values())
    out[name] = dict(trades=len(tr), net_closed=round(sum(x['net'] for x in tr), 2), open_at_end=len(m.active), balance=round(m.balance, 2), equity=round(m.eq, 2),
                     failed=m.failed, fail=m.phases[1] if m.failed else None, max_eq_dd=round(m.max_dd, 2), counts=dict(m.counts),
                     rejected=len(rej), rejected_by_reason=dict(Counter(w for x in rej for w in (x['why'] or ['unknown']))),
                     rejected_by_ea=dict(Counter(x['ea'] for x in rej)), by_ea={k: dict(trades=v[0], net=round(v[1], 2)) for k, v in eas.items()},
                     daily={k: round(v, 2) for k, v in sorted(days.items())}, payouts=getattr(m, 'payouts', []), trade_list=[dict(ea=x['ea'], op=x['op'], cl=x['cl'], net=round(x['net'], 2)) for x in tr], blocked_list=rej, withdrawn=round(getattr(m, 'withdrawn', 0.0), 2), sample_trade_keys=sorted(tr[0].keys()) if tr else None)
    print(name, {k: v for k, v in out[name].items() if k not in ('daily', 'by_ea', 'fail')}, flush=True)
(H / f"GUARD12-{'-'.join(NAMES)}{'-trades' if 'trades' in _s.argv else ''}.json").write_text(json.dumps(out, indent=1, default=str))
