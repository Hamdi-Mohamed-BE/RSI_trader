"""2026-12-24 owner: "merge these [every EA with >= 100R] into a new profile, call it aggressive top EAs; show me its results on the FTMO sim and the 2026 run like before;
if I approve we build it" + "show me its graph side by side with the current one, guarded and not guarded".
AGG = 14 lanes (12 + Gold ATR Candle + Gold Channel Breakout, owner 2026-12-24) (Top EAs Nasdaq USDJPY Gold 2026-12-24 ALL100R list without near-copies of the same trades): Nasdaq Efficiency Breakout, USDJPY G7 + G8 (both full risk = the merged EA at
full risk per slot; the merged lane itself is not added again), NQ Box A1, NQ Box B2 (raw NQ Box / trend dropped: A1 / B2 are their optimised copies), Nasdaq 5M EMA120, Overnight Bias ORB,
Noise Band, Morning Momentum, US500 Efficiency Breakout, USDJPY London, USDJPY Gotobi. CUR = the installed profile (Best 1-Step 12 EAs, Nasdaq 5M EMA120 = INPUTS-NE120).
Guard model = the installed guard as of today: per-entry 0.5% of balance, open risk <= 2.8%, symbol <= 3 x the per-entry cap, daily reserve / latch 2.8% (owner 2026-12-24), 7 entries / 3 losses.
(Gold Breakout pair-once rule: no Gold Breakout lane in AGG; the sim never modelled pending orders.) Every EA 0.5% (house rule). In-sample, selected with hindsight (top R list).
  sims  : FTMO 1-Step $100k MC 2,000 (frozen engines of Best 1-Step 13 Since 2019 sims.py + guard limits patched to 2.8%): challenge guarded / no guard, funded REINSTALL.
  path  : 2026 path (challenge 2026-01-01, payout every 30 d, rebuy after failure) FTMO 1-Step (fullpath engine, 2.8%) guarded + no guard; FTMO 2-Step (firm_engine, Current 12 FTMO_2S
          guard picks with open risk 2.8%). Fees 1-Step EUR 399 = $463, 2-Step EUR 439 = $509 refundable.
  chart : continuous $100k account 2020-01-01 -> 2026-12-15, fixed $100k reference (no compounding, no withdrawals, keeps trading after an FTMO limit is touched; first touch marked),
          guarded vs no guard, CUR vs AGG.
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with numba --with matplotlib python study.py stream | sims [workers] | path | chart"""
import importlib.util, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
AGG = ['viewer-ndq-nx', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily', 'nq-box-a1', 'nq-box-b2', 'nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'noise-band-ql2-nq', 'twin-mom',
       'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'gold-breakout-ql-a']
# 2026-12-24 owner: "remove gold ATR candle, remove anything with PF less than 1.2" -> Gold ATR Candle (PF 1.14) and US500 Efficiency Breakout (PF 1.16) removed; 12 EAs, all PF >= 1.26   # 2026-12-24 owner: "for the aggressive one add to it this too" (Gold ATR Candle +96.3R, Gold Channel Breakout +93.1R)
NE = B / 'Best 1-Step Nasdaq EMA120 2026-12-24/INPUTS-NE120.json'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def stream():
    ne = json.loads(NE.read_text(encoding='utf-8')); pool = json.loads((B / 'Three Profiles 2026-12-24/POOL.json').read_text(encoding='utf-8'))
    add = json.loads((B / 'Best 1-Step Add Noise Band QL 2026-12-24/INPUTS-ADD.json').read_text(encoding='utf-8'))
    src = {k: [c for c in ne['candidates'] if c['ea'] == k] for k in ('viewer-ndq-nx', 'nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'twin-mom', 'usdjpy-london-open-momentum', 'usdjpy-gotobi')}
    src['noise-band-ql2-nq'] = [c for c in add['candidates'] if c['ea'] == 'noise-band-ql2-nq']
    for k in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily', 'nq-box-a1', 'nq-box-b2', 'us500-nasdaq-efficiency-breakout', 'atr-candle-breakout-xau', 'gold-breakout-ql-a'):
        src[k] = [dict(c, ea=k) for c in pool['lanes'][k]['candidates']]
    cs = sorted([c for k in AGG for c in src[k]], key=lambda c: (c['op'], c['ea']))
    assert all(src[k] for k in AGG) and len({c['id'] for c in cs}) == len(cs), 'empty lane or duplicate id'
    d = dict(ne, candidates=cs, _note='Aggressive Top EAs 2026-12-24: 12 lanes (PF >= 1.2) ' + ', '.join(AGG))
    for n in ('AGG', 'AGGNG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    for n in ('CUR', 'CURNG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(ne, separators=(',', ':')), encoding='utf-8')
    BD = load('bd', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py')
    for n, x in (('AGG', cs), ('CUR', ne['candidates'])):
        r = [BD.R(c) for c in x]; print(n, len({c['ea'] for c in x}), 'EAs', len(x), 'trades R', round(sum(r), 1), 'PF', round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3))


REP = None
def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    LIMV = os.environ.get('CALYX_LIM', '0.025')   # 2026-12-24 owner reverted the guard to 2.5%; CALYX_LIM=0.028 reproduces the r28/ runs
    SM.LIM_NEW = SM.LIM_NEW.replace('0.025 * self.balance', LIMV + ' * self.balance'); assert LIMV in SM.LIM_NEW
    orig = SM.patch
    def patch(mod, fn, pairs):
        if fn.__name__ == 'limits': pairs = list(pairs) + [('DAILY_RESERVE * self.C', LIMV + ' * self.C')]
        return orig(mod, fn, pairs)
    SM.patch = patch
    g, S, F1 = SM.engines(name); F1.DAILY_RESERVE = float(LIMV); prev = S.T.splan_for
    def splan_for(window):
        p = prev(window); sp = p['risk']['specs']; sp.setdefault('US500', dict(sp['USTEC'])); return p
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


JOBS = [('ch', 'AGG'), ('fu', 'AGG'), ('ch', 'CUR'), ('fu', 'CUR'), ('ch', 'AGGNG'), ('ch', 'CURNG')]
def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def path():
    P = load('p26', B / 'Profiles 2026 FTMO 2026-12-24/prof2026.py.src') if False else None
    src = (B / 'Best 1-Step Last Week 2026-12-20/fullpath.py').read_text(encoding='utf-8')
    for a, b in [('cycle_ok_from = t0 + 14 * 86400', 'cycle_ok_from = t0 + CYCLE * 86400'),
                 ("return dict(status='open', t=None, payout=0.0, trades=n)", "return dict(status='open', t=None, payout=0.0, trades=n, balance=round(bal, 2))")]:
        assert src.count(a) == 1; src = src.replace(a, b)
    n = src.count('0.025 *'); assert n == 3, n   # 2026-12-24: guard back to 2.5% (installed)
    CODE = compile(src.split("if __name__ == '__main__':")[0], 'fullpath30', 'exec'); FEE1, FEE2 = 399 * 1.16, 439 * 1.16

    def one_step(inp, guard):
        G = dict(__name__='fp', __file__=str(B / 'Best 1-Step Last Week 2026-12-20/fullpath.py')); exec(CODE, G)
        G['CYCLE'] = 30; G['SRC'] = inp; G['SPEC'].update({'US500': (0.05, 0.01)}); G['load']()
        pts, pday = G['pts'], G['pday']; ev = []; t = pts(date(2026, 1, 1)); te = pts(G['END']); funded = False; start = t; ch = 1
        while t < te:
            r = G['phase'](100000, guard, t, funded, te); d = pday(r['t']) if r['t'] else None
            if funded:
                if r['status'] == 'paid': ev.append(dict(event='payout', day=d.isoformat(), amount=round(r['payout'], 2)))
                elif r['status'] == 'open': ev.append(dict(event='funded cycle open at data end', balance=r.get('balance')))
                else: ev.append(dict(event='funded account BREACHED', day=d.isoformat(), kind=r.get('kind')))
            else: ev.append(dict(event=f"challenge {ch} {r['status']}", start=pday(start).isoformat(), day=d.isoformat() if d else None, kind=r.get('kind')))
            if r['status'] == 'open': break
            if r['status'] == 'passed': funded = True; t = start = pts(d + timedelta(days=G['HANDOVER_DAYS']))
            elif r['status'] == 'paid': t = start = r['t']
            else: funded = False; ch += 1; t = start = pts(d + timedelta(days=1))
        paid = sum(e.get('amount', 0) for e in ev)
        return dict(firm='FTMO 1-Step', guard=guard, attempts=ch, fees=round(FEE1 * ch, 2), paid=round(paid, 2), net=round(paid - FEE1 * ch, 2), events=ev)

    sys.path.insert(0, str(B / 'Three Profiles 2026-12-24/firm_guards')); import numpy as np
    from firm_engine import load as fload, run, MAXP; from common import FIRMS
    F = dict(FIRMS['FTMO_2S']); v = list(F['v']); v[8] = FEE2 / F['size']; F['v'] = tuple(v); F['fee'] = FEE2; D0 = date(2020, 1, 1); START = (date(2026, 1, 1) - D0).days
    Sx = json.loads((B / 'Three Profiles 2026-12-24/firm_guards/SEARCH-CUR.json').read_text(encoding='utf-8'))['FTMO_2S']

    def two_step(inp):
        E = fload(inp); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); first = np.searchsorted(E['day'], np.arange(E['nd'] + 2)); nd = E['nd']
        pc = np.array(Sx['challenge_pick']['p'], float); pf = np.array(Sx['funded_pick']['p'], float)
        pf[0], pf[2], pf[3] = 0.004, 0.03, 0.0   # installed FTMO 2-Step funded preset since 2026-12-24 = the FTMO 2-Step study pick (0.4%, daily reserve 3%, no open-risk cap)
        s = START; ev = []; fees = 0.0; att = 0
        while s < nd:
            att += 1; fees += FEE2; op = np.zeros((MAXP, 2)); st, days = run(*A, first[s], s, nd - s, 0, pc, op)
            if st == 0: ev.append(dict(event=f'challenge {att} still running', start=str(D0 + timedelta(s)))); break
            dd = s + days - 1
            if st == 2: ev.append(dict(event=f'challenge {att} FAILED', day=str(D0 + timedelta(dd)))); s = dd + 1; continue
            ev.append(dict(event=f'challenge {att} passed (both phases)', day=str(D0 + timedelta(dd)), days=int(days))); f0 = dd + 4
            if f0 >= nd: break
            op = np.zeros((MAXP, 2)); u, npay = run(*A, first[f0], f0, nd - f0, 1, pf, op)
            for q in range(npay): ev.append(dict(event='payout', day=str(D0 + timedelta(f0 + int(op[q, 0]))), amount=round(float(op[q, 1]) * 1e5, 2)))
            if u < -1: ev.append(dict(event='funded account BREACHED', day=str(D0 + timedelta(f0 - u - 1)))); s = f0 - u; continue
            break
        paid = sum(e.get('amount', 0) for e in ev)
        return dict(firm='FTMO 2-Step', attempts=att, fees=round(fees, 2), paid=round(paid, 2), net=round(paid - fees, 2), events=ev)

    out = {}
    for n in ('CUR', 'AGG'):
        inp = H / f'INPUTS-{n}.json'; out[n] = dict(FTMO_1S_guard=one_step(inp, True), FTMO_1S_noguard=one_step(inp, False), FTMO_2S=two_step(inp))
        for k, x in out[n].items(): print(n, k, 'attempts', x['attempts'], 'fees', round(x['fees']), 'paid', round(x['paid']), 'net', round(x['net']), flush=True)
    (H / 'PATH2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for n, v in out.items():
        for k, x in v.items():
            print('==', n, k)
            for e in x['events']: print('    ', e)


def chart():
    import numpy as np, matplotlib
    matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
    src = (B / 'Best 1-Step Last Week 2026-12-20/week.py').read_text(encoding='utf-8')
    pairs = [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
             ('        if failed: break\n', ''),
             ('c = x; lot, why = lots_for(bal, c, guard)', 'c = x; lot, why = lots_for(C, c, guard)'),   # fixed $100k reference: no compounding
             ('e = eq(); cap = 0.005 * bal', 'e = eq(); cap = 0.005 * C'),
             ('+ risk > 0.025 * bal + 1e-7', '+ risk > 0.025 * C + 1e-7'),
             ("        if e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=t, equity=round(e, 2))\n        elif e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))",
              "        if failed is None and e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=t, equity=round(e, 2))\n        elif failed is None and e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))")]
    for a, b in pairs: assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
    n = src.count('0.025 * C'); assert n == 2, n   # guard 2.5% (installed again 2026-12-24)
    code = compile(src.split("if __name__ == '__main__':")[0], 'week_cont', 'exec'); res = {}
    for name in ('CUR', 'AGG'):
        for guard in (True, False):
            G = dict(__name__='wk', __file__=str(B / 'Best 1-Step Last Week 2026-12-20/week.py')); sys.argv = ['x', '2020-01-01']; exec(code, G)
            G['A'] = datetime(2020, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / f'INPUTS-{name}.json'
            G['SPEC']['US500'] = dict(minimum=0.05, step=0.01); r = G['run'](100000, guard); res[(name, guard)] = r
            tr = sorted(r['trades'], key=lambda x: x['cl'] or x['op']); net = np.array([x['net'] for x in tr]); eqc = np.cumsum(net); dd = float((np.maximum.accumulate(np.r_[0, eqc])[1:] - eqc).max())
            yrs = {}
            for x in tr: y = datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc).year; yrs[y] = yrs.get(y, 0) + x['net']
            print(name, 'guard' if guard else 'noguard', 'trades', len(tr), 'net', round(net.sum()), 'R', round(net.sum() / 500, 1), 'closed DD $', round(dd), 'blocked', len(r['blocked']),
                  'first FTMO limit touch', r['failed'], {y: round(v) for y, v in sorted(yrs.items())}, flush=True)
    M = (datetime(2026, 12, 15) - datetime(2020, 1, 1)).days / 30.4375
    summ = {}
    fig, axes = plt.subplots(1, 2, figsize=(17, 7), dpi=120, sharey=True)
    for ax, guard in zip(axes, (True, False)):
        for name, col in (('CUR', '#0072B2'), ('AGG', '#D55E00')):
            r = res[(name, guard)]; tr = sorted(r['trades'], key=lambda x: x['cl'] or x['op'])
            t = [datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc) for x in tr]; e = np.cumsum([x['net'] for x in tr]) / 1000
            dd = float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()); pf = sum(x['net'] for x in tr if x['net'] > 0) / -sum(x['net'] for x in tr if x['net'] < 0)
            lab = {'CUR': 'Current profile (12 EAs)', 'AGG': 'Aggressive Top EAs (12 EAs, PF >= 1.2)'}[name]
            summ[f"{name}_{'guard' if guard else 'noguard'}"] = dict(trades=len(tr), per_month=round(len(tr) / M, 1), per_day=round(len(tr) / M / 21.74, 2), net=round(e[-1] * 1000), R=round(e[-1] * 1000 / 500, 1),
                                                                    PF=round(pf, 2), closed_dd=round(dd * 1000), blocked=len(r['blocked']), first_ftmo_limit=r['failed'])
            ax.plot(t, e, color=col, lw=2, label=f"{lab}: +\\${e[-1]:,.0f}k ({e[-1] * 2:+.0f}R), PF {pf:.2f}, closed DD \\${dd:,.1f}k, {len(tr) / M:.0f} trades/month")
            if r['failed']:
                ft = datetime.fromtimestamp(r['failed']['t'], timezone.utc); fe = np.interp(r['failed']['t'], [x['cl'] or x['op'] for x in tr], e)
                ax.plot([ft], [fe], marker='x', color=col, ms=11, mew=3); ax.annotate(f"first FTMO limit touch ({r['failed']['kind']}) {ft:%Y-%m-%d}", (ft, fe), xytext=(8, -14), textcoords='offset points', color=col, fontsize=8)
        ax.set_title(('GUARDED (installed FTMO 1-Step guard: 0.5% per entry, open risk <= 2.5%, symbol 3x, daily reserve 2.5%)' if guard else 'NO GUARD (every trade at 0.5%)'), fontsize=10, loc='left')
        ax.grid(alpha=0.25); ax.axhline(0, color='#999', lw=0.8); ax.legend(loc='upper left', frameon=False, fontsize=9); ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    axes[0].set_ylabel('Cumulative profit, \\$ thousands (fixed \\$100k account, 0.5% = \\$500 = 1R, no compounding)')
    fig.suptitle('Current profile vs Aggressive Top EAs, 2020-01-01 -> 2026-12-15 (keeps trading after an FTMO limit is touched; x = first touch)', fontsize=11)
    fig.tight_layout(); fig.savefig(H / 'SIDE_BY_SIDE.png', bbox_inches='tight'); (H / 'CHART.json').write_text(json.dumps(summ, indent=1, default=str), encoding='utf-8'); print(json.dumps(summ, indent=1, default=str))


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'stream': stream()
    elif a == 'path': path()
    elif a == 'chart': chart()
    else:
        todo = [j for j in JOBS if not out_file(j).exists()]; print('todo', todo, flush=True)
        with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
            for j in ex.map(job, todo): print('finished', *j, flush=True)
        print('ALL DONE', flush=True)
