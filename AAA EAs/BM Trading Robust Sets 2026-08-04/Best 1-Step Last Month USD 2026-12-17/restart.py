"""Owner 2026-12-17: "do the same for the last 3 years". Same engine and settings as guard12.py (funded FTMO 1-Step, $100k, 0.5% of balance, rewards every 14 days,
90% split, guard ON = INSTALLED / OFF). A single account breaches FTMO's 10% trailing limit on 2024-01-30/31 in BOTH versions, so this runs the realistic sequence:
after a breach a NEW $100k funded account starts the next day (the challenge time and the fee are NOT modelled; breaches are counted).
A breached account's open positions are valued at the breach equity. python restart.py <name ...> start=YYYY-MM-DD days=N  -> RESTART-<names>.json"""
import importlib.util, json, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
spec = importlib.util.spec_from_file_location('s13', S13 / 'sims.py'); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); M.H = H
kv = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); NAMES = [x for x in sys.argv[1:] if '=' not in x]
D0 = date.fromisoformat(kv.get('start', '2023-12-15')); DAYS = int(kv.get('days', 1096)); END = D0 + timedelta(days=DAYS)
out = {}
for name in NAMES:
    M.STREAM[name] = name; g, S, F1 = M.engines(name); Cmp = S.C; P = Cmp.P; E = Cmp.E
    if name.endswith('F') or name.endswith('FR'):                                        # floor stop ON (installed default FTMO1FloorStop=true, buffer 2%); Ready for FTMO sets it OFF
        F1.FLOOR_BUFFER = 0.02; F1.Profile.limits.__globals__['FLOOR_BUFFER'] = 0.02
    Base = g.make_funded(S, F1, 'REINSTALL'); guard = not name.endswith('NG')

    class Acct(Base):
        def reject_reason(self, row, t, risk, margin):
            if self.failed: return 'permanent_hard_failure'
            return Base.reject_reason(self, row, t, risk, margin) if guard else None
    data, plan, events, epochs = S.setup(name); r = S.RISKS['0.50']
    ev = list(P.window(events, epochs, P.midnight(D0), P.midnight(END)))
    accounts = []; d = D0; i = 0
    while d < END:
        s = P.start_dict(d, (END - d).days); m = Acct(plan, name, s, True, r); t0 = P.midnight(d); blocked = Counter(); fail_t = None; floorblk = []; fb = 0; frozen_t = None
        while i < len(ev) and ev[i][0] < t0 - 1e-6: i += 1
        while i < len(ev):
            t, kind, pr_, key, row, mark = ev[i]; i += 1
            if kind == 0: m.day_reset(t)
            elif kind in (1, 4):
                if row['id'] in m.active: m.closing(row, t)
            elif kind == 2: m.mark(row, mark, t)
            else:
                n0 = len(m.active); m.opening(row, t)
                if len(m.active) == n0:
                    blocked[row['ea']] += 1
                    if m.counts.get('soft_total_buffer9200', 0) > fb: floorblk.append(t)
                    fb = m.counts.get('soft_total_buffer9200', 0)
            if m.failed: fail_t = m.phases[1]['fail_epoch']; break
            if name.endswith('FR') and floorblk and not m.active: frozen_t = t; break     # FR: frozen at the floor buffer with nothing open = cannot recover -> new account
        if fail_t is None and frozen_t is None: m.observe(s['horizon_epoch'] - 1e-4)
        if m.failed and fail_t is None: fail_t = m.phases[1]['fail_epoch']
        open_loss = (m.phases[1]['terminal_equity'] - m.balance) if fail_t else 0.0 if frozen_t else sum(p['entry_cash'] for p in m.active.values())
        end_t = fail_t or frozen_t
        accounts.append(dict(start=d.isoformat(), end=datetime.fromtimestamp(end_t, timezone.utc).isoformat() if end_t else END.isoformat(),
                             breached=m.phases[1].get('hard_failure_kind') if fail_t else ('frozen' if frozen_t else None), trades=[dict(ea=x['ea'], cl=x['cl'], net=round(x['net'], 2)) for x in m.trades],
                             open_at_end_value=round(open_loss, 2), payouts=m.payouts, withdrawn=round(m.withdrawn, 2), end_balance=round(m.balance, 2),
                             max_eq_dd=round(m.max_dd, 2), blocked=dict(blocked), floor_blocked=floorblk, counts=dict(m.counts)))
        a = accounts[-1]; print(name, 'account', len(accounts), a['start'], '->', a['end'][:10], a['breached'], 'trades', len(a['trades']), 'paid', round(sum(p['payout'] for p in a['payouts'])), flush=True)
        if not end_t: break
        d = datetime.fromtimestamp(end_t, timezone.utc).date() + timedelta(days=1)
    out[name] = accounts
(H / f"RESTART-{'-'.join(NAMES)}.json").write_text(json.dumps(out, indent=1, default=str))
