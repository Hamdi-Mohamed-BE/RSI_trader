"""Owner 2026-12-04: "run simulation with all guards active as shown ready for ftmo". Guarded FTMO 1-Step sim of the Best 1-Step profile
(CUR = 11 EAs, stream INPUTS_N75_GBA: Nasdaq 5M x0.75, weekend / holiday flat applied) and CUR + raw Morning Momentum (MOM = INPUTS_N75_GBA_MOM).

Engines (frozen, unchanged): Prop Portfolio Selection 2026-11-03 f1_profile.Profile = the CalyxFTMOGuard of the 1-Step profile (floor + 2%, daily reserve /
latch 2.5%, best-day cap 4.5%, caps 4.5x / 3x, 7 entries / 3 losses a day, margin proxy, 3 s, target gate in the challenge), loaded through
Portfolio P7 2026-11-10/p7.engines(); $100k; weekday history starts 2021-10-07 -> 2026-10-06 and MC (same pool / seed).
  challenge: f1_profile.main -> F1P-<CUR|MOM>-<risk>.json (180-day horizon, as every earlier F1P run).
  funded   : NEW class Funded1S (below) on the frozen funded income engine (compare.Funded = income.Income; payouts every 14 days, all profit
             withdrawn, 90% split here) with FTMO 1-Step funded rules from Multi Firm Funded 2026-11-17/RULES.md: 3% daily from the midnight
             balance, max loss = highest end-of-day balance - 10% (firm floor locks at the initial balance), reward needs best day <= 50% of the
             cycle profit, reward resets the trailing limit. Guard = f1_profile.Profile.limits (FTMOPhase=3: no target gate; best-day cap 4.5%
             stays on, as in the source). Guard floor = HWM - 10% with NO lock (as the source: FTMOHardFloor()).
             Two modes:
               AS_BUILT  : the guard fails closed on any balance operation (CalyxFTMOGuard.mqh 'Any funding/withdrawal ... return false'),
                           so after reward #1 no new entries -> the account ends 'locked' (income = first reward only).
               REINSTALL : the owner re-runs Ready for FTMO (Funded) after each reward, re-basing the guard to the new balance.
             -> F1F-<CUR|MOM>-<risk>-<AS_BUILT|REINSTALL>.json (history 365 d starts, MC 39 x 28-day blocks, as the frozen income engine).
Not modelled: news guard +-2 min closes (funded), minimum-lot 3x fallback (never binds at $100k), no-opposite (OFF in Ready for FTMO).
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import importlib.util, json, random, sys, time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
STREAMS = {'CUR': MF / 'INPUTS_N75_GBA.json', 'MOM': MF / 'INPUTS_N75_GBA_MOM.json'}
SPLIT_1S = 0.90
UK_SPEC = dict(contract=1, leverage=15, minimum=0.05, step=0.01, maximum=500)
JOBS = ([('ch', n, r, None) for n in ('CUR', 'MOM') for r in ('0.50', '0.75')]
        + [('fu', n, r, mode) for n in ('CUR', 'MOM') for r in ('0.50', '0.75') for mode in ('REINSTALL', 'AS_BUILT')])


def p7():
    spec = importlib.util.spec_from_file_location('p7', B / 'Portfolio P7 2026-11-10/p7.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.H = H; return m


def freeze_check(S):
    """Engine code must match FROZEN.json exactly. The frozen SOURCE list (old FTMO/PropReady package guards and SETs mirrored by the 2-step
    engine) has changed through later deployments (cap choice, weekend flat, ...); this study simulates the Best 1-Step guard instead, so
    changed sources are recorded in FREEZE_DISCLOSURE.json, not asserted."""
    f = S.PR.read(S.E.R / 'FROZEN.json')
    assert all(S.sha(p) == v for p, v in f['files'].items()), 'frozen engine code changed'
    changed = [p for p, v in f['source_files'].items() if S.sha(p) != v]
    out = H / 'FREEZE_DISCLOSURE.json'
    if not out.exists(): out.write_text(json.dumps(dict(engine_code='unchanged', changed_sources=changed), indent=1), encoding='utf-8')


def engines():
    m = p7(); S, F1, *_ = m.engines()
    S.E.verify_freeze = lambda: freeze_check(S)
    base = S.T.splan_for                                                       # UK100 spec exactly as Best 1-Step UK100 Monday 2026-11-11/study.py

    def splan_for(window):
        plan = base(window); plan['risk']['specs'].setdefault('UK100', dict(UK_SPEC)); return plan
    S.T.splan_for = splan_for
    for n in STREAMS: S.CANDIDATES[n] = dict(label=n, guard=True, risks=m.RISKS, members=None)
    return S, F1


def make_funded(S, F1, mode):
    Cmp = S.C; I = Cmp.I; E = Cmp.E; P = Cmp.P

    class Funded1S(Cmp.Funded):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw); self.hwm = self.C; self.locked = False; self.cycle_start = self.start['epoch']

        def floor(self): return self.hwm - 0.10 * self.C                         # guard floor (no lock), used by Profile.limits

        def firm_floor(self): return min(self.hwm - 0.10 * self.C, self.C)        # FTMO: trailing, locks at the initial balance

        def day_reset(self, t):
            if not self.failed: self.hwm = max(self.hwm, self.balance)
            super().day_reset(t)
            if self.locked and not self.dead and not self.active: self.dead = ('locked', self.lock_epoch)

        def observe(self, t):
            super().observe(t)
            if self.failed: return
            if self.eq <= self.firm_floor() + 1e-8 or self.eq <= self.anchor - 0.03 * self.C + 1e-8:
                kind = 'trailing' if self.eq <= self.firm_floor() + 1e-8 else 'daily'; p = self.phases[1]
                p.update(status='failed', fail_epoch=t, terminal_balance=self.balance, terminal_equity=self.eq, terminal_daily_anchor=self.anchor, hard_failure_kind=kind)
                self.failed = True; self.counts['ftmo1_' + kind + '_breach'] += 1
            elif self.eq <= self.anchor - F1.DAILY_RESERVE * self.C + 1e-8: self.day_stopped = True

        def check(self, t):
            if self.failed or self.active or self.locked: return
            first = self.current()['first_trade_epoch']
            if first is None: return
            if self.next_ok is None: self.next_ok = P.midnight(E.day_of(first) + timedelta(days=P.FIRST_AFTER))
            if t < self.next_ok - 1e-6: return
            profit = round(self.balance - self.C, 2)
            if profit < 20 * self.k - 1e-9: return
            days = defaultdict(float)
            for x in self.trades:
                if x['cl'] >= self.cycle_start: days[E.day_of(x['cl'])] += x['net']
            if max(days.values(), default=0.0) > 0.5 * profit + 1e-8: self.counts['reward_blocked_best_day'] += 1; return
            self.payouts.append(dict(epoch=t, profit=profit, payout=round(SPLIT_1S * profit, 2)))
            self.withdrawn = round(self.withdrawn + profit, 2)
            self.balance = round(self.balance - profit, 2); self.anchor -= profit; self.eq = self.balance
            self.peak = self.eq; self.closed_peak = self.balance; self.hwm = self.balance     # reward resets the trailing limit (firm and reinstalled guard)
            self.next_ok = P.midnight(E.day_of(t) + timedelta(days=14)); self.cycle_start = t
            if mode == 'AS_BUILT': self.locked = True; self.lock_epoch = t

        def reject_reason(self, row, t, risk, margin):
            if self.failed: return 'permanent_hard_failure'
            if self.locked: return 'guard_fail_closed_after_withdrawal'
            r = F1.Profile.limits(self, row, t, risk, margin)
            return 'soft_total_buffer9200' if r == 'trailing_floor_buffer' else r          # reuse the frozen 30-day freeze detector
    return Funded1S


def funded_one(S, Cls, plan, name, r, d, days, ev):
    Cmp = S.C; P = Cmp.P; E = Cmp.E
    s = P.start_dict(d, days); m = Cls(plan, name, s, True, r)
    for t, kind, pr_, key, row, mark in ev:
        if kind == 0:
            m.day_reset(t)
            if m.dead: break
        elif kind in (1, 4): m.closing(row, t)
        elif kind == 2: m.mark(row, mark, t)
        else: m.opening(row, t)
        if m.failed and not m.dead: m.dead = ('breach', m.phases[1]['fail_epoch'])
    if not m.dead:
        m.observe(s['horizon_epoch'] - 1e-4)
        if m.failed: m.dead = ('breach', m.phases[1]['fail_epoch'])
    nets = round(sum(x['net'] for x in m.trades), 2); open_cash = round(sum(p['entry_cash'] for p in m.active.values()), 2)
    assert abs((m.withdrawn + m.balance - m.C) - (nets + open_cash)) < 0.05 * (1 + len(m.trades) + len(m.payouts)), 'accounting'
    end_epoch = m.dead[1] if m.dead else s['horizon_epoch']; alive = max(1e-9, (end_epoch - s['epoch']) / 86400)
    pays = [p for p in m.payouts if p['epoch'] <= end_epoch + 1e-6]
    return dict(start=d.isoformat(), end=m.dead[0] if m.dead else 'alive', alive_days=round(alive, 2), payouts=len(pays),
                income=round(sum(p['payout'] for p in pays), 2), first_year_income=round(sum(p['payout'] for p in pays if p['epoch'] < s['epoch'] + 365 * 86400), 2),
                trades=len(m.trades), first_payout_day=None if not pays else (E.day_of(pays[0]['epoch']) - d).days + 1,
                first_payout=None if not pays else pays[0]['payout'], eqdd=round(m.max_dd, 1),
                best_day_blocks=m.counts.get('reward_blocked_best_day', 0))


def funded(name, risk, mode):
    S, F1 = engines(); Cmp = S.C; P = Cmp.P; I = Cmp.I; L = Cmp.L; T = Cmp.T
    Cls = make_funded(S, F1, mode); r = S.RISKS[risk]; began = time.time(); Cmp.E.verify_freeze()
    data, plan, events, epochs = S.setup(name); pool, mondays, index, priority = Cmp.mc_pool(data, plan); sd = date(2030, 1, 7)
    rows = []; d = P.DATA_START
    while d <= I.HIST_LAST_START:
        if d.weekday() < 5: rows.append(funded_one(S, Cls, plan, name, r, d, I.HIST_DAYS, P.window(events, epochs, P.midnight(d), P.midnight(d + timedelta(days=I.HIST_DAYS)))))
        d += timedelta(days=1)
    out = dict(candidate=name, risk=r, mode=mode, hist=L.summarize(rows, I.HIST_DAYS))
    days = T.BLOCK_DAYS * I.MC_BLOCKS; rng = random.Random(I.MC_SEED)
    mc = [funded_one(S, Cls, plan, name, r, sd, days, P.path_events(pool, mondays, index, rng, sd, priority, I.MC_BLOCKS)) for _ in range(P.PATHS)]
    out['mc'] = L.summarize(mc, days)
    for k, rr in (('hist', rows), ('mc', mc)):
        fp = sorted(x['first_payout_day'] for x in rr if x['first_payout_day'])
        out[k].update(first_payout_day_median=fp[(len(fp) - 1) // 2] if fp else None, first_payout_median=sorted(x['first_payout'] for x in rr if x['first_payout'])[(len(fp) - 1) // 2] if fp else None,
                      ends_breach=round(sum(x['end'] == 'breach' for x in rr) / len(rr), 4), best_day_blocked_share=round(sum(x['best_day_blocks'] > 0 for x in rr) / len(rr), 4))
    out['seconds'] = round(time.time() - began)
    (H / f'F1F-{name}-{risk}-{mode}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print('done funded', name, risk, mode, out['seconds'], flush=True)


def run(job):
    kind, name, risk, mode = job
    if kind == 'ch': S, F1 = engines(); F1.main(name, risk)
    else: funded(name, risk, mode)
    return job


def out_file(j): return H / (f'F1P-{j[1]}-{j[2]}.json' if j[0] == 'ch' else f'F1F-{j[1]}-{j[2]}-{j[3]}.json')


if __name__ == '__main__':
    for n, src in STREAMS.items():
        dst = H / f'INPUTS-{n}.json'
        d = json.loads(src.read_text(encoding='utf-8')); filled = 0     # lane rows from later studies lack fields the frozen engine reads
        for c in d['candidates']:
            for k, v in (('end_censored', False), ('sl', None), ('tp', None), ('source_forced_close_epoch', None), ('close_price', c['open_price'])):
                if k not in c: c[k] = v; filled += 1
        txt = json.dumps(d, separators=(',', ':'))
        if not dst.exists() or dst.read_text(encoding='utf-8') != txt: dst.write_text(txt, encoding='utf-8'); print('INPUTS', n, len(d['candidates']), 'fields filled', filled, flush=True)
    if len(sys.argv) > 2 and sys.argv[1] == 'one': print(run(tuple(None if x == '-' else x for x in sys.argv[2:6]))); sys.exit()
    todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
