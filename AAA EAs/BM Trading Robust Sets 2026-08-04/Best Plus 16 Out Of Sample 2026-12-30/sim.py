"""Best Plus 16 out of sample (owner 2026-12-30: "use 2020-2022 as out of sample too", with 2017-2020): FTMO 1-Step sims on INPUTS-BP16OOS (build.py, 2017-01-02 -> 2022-01-03),
SAME engine and settings as the in-sample results (Best Plus 16 18 FTMO Sim 2026-12-30/search.py + days.py: guard NEW_US2, trailing 10% floor, payout every 30 d):
  P1  = the one-click BATs: 0.25% challenge / 0.20% funded, open 2.5%, reserve 2.5%, no 7/3;   INST = the old guard BATs: 0.5% both, 7/3 on.
History: every weekday start 2017-01-02 -> 2021-06-30 (challenge <= 180 d inside the data; funded scored over 12 months when the 12 months fit before 2022-01-03),
split 2017-2019 starts / 2020-2021 starts. Single paths from 2017-01-02 and 2020-01-02 ($100k / $25k / $10k, fees $463 / $232 / $104). Stress: every trade -0.04R.
-> OOS.json.  Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers]"""
import importlib.util, json, math, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; UTC = timezone.utc; DAY = 86400; BPF = H.parent / 'Best Plus 16 18 FTMO Sim 2026-12-30'
s = importlib.util.spec_from_file_location('srch', BPF / 'search.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
CFGS = {'P1 one-click 0.25/0.20': dict(RC=0.0025, RF=0.002, OPEN=0.025, RES=0.025, LIM73=False, SYMM=3.0, SYMUS=0.02), 'INST old 0.5% 7/3': S.INSTALLED}
END_D = date(2022, 1, 3); STARTS = [date(2017, 1, 2) + timedelta(days=i) for i in range((date(2021, 6, 30) - date(2017, 1, 2)).days) if (date(2017, 1, 2) + timedelta(days=i)).weekday() < 5]
F = None


def stream(cost):
    name = 'BP16OOS' if cost == 0 else f'BP16OOSS{int(cost * 100):02d}'; p = H / f'INPUTS-{name}.json'
    if not p.exists():
        d = json.loads((H / 'INPUTS-BP16OOS.json').read_text())
        for c in d['candidates']: c['unit_gross'] -= cost * c['unit_risk']; c['marks'] = [[t, v - cost * c['unit_risk']] for t, v in c['marks']]
        p.write_text(json.dumps(d))
    return name


def init(name='BP16OOS'):
    global F
    sp = importlib.util.spec_from_file_location('bps_sim', S.BPS / 'sim.py'); SIM = importlib.util.module_from_spec(sp); sp.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + S.XP; F = SIM.setup(name, 0, 0); FP = F.FP; FP.TRAIL = True; FP.CURR = 0.005
    FP.SIM_START, FP.END = date(2016, 12, 31), END_D; FP.load()   # daily reset events must start before 2017 (engine default 2020)
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURR / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    pend0 = FP.PEND; FP.GBLOT = GBLOT; FP.PEND = lambda t, c, live, bal: tuple(v * FP.CURR / 0.005 for v in pend0(t, c, live, bal)); S.F = F


def setcfg(cfg):
    FP = F.FP; FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    for k, v in cfg.items(): setattr(FP, k, v)


def one(a):
    cfg, C, d = a; setcfg(cfg); FP = F.FP; t0 = FP.pts(d); END = FP.pts(END_D)
    ch = FP.phase(C, True, t0, False, min(END, t0 + 365 * DAY)); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 365 * DAY, END)
    FP.PAYS = []; fu = FP.phase(C, True, tf, True, tend)
    out.update(full12=tf + 365 * DAY <= END, fu_end=fu['status'], alive_days=round(((fu['t'] if fu['status'] == 'breach' else tend) - tf) / DAY, 1), paid=round(sum(p for _, p in FP.PAYS)))
    return out


def summ(res):
    n = len(res); ps = sorted(x['pass_days'] for x in res if x['ch'] == 'passed'); q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None  # noqa: E731
    f12 = [x for x in res if x['ch'] == 'passed' and x['full12']]
    return dict(starts=n, pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1),
                challenges_lost=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), days_median=q(ps, .5),
                funded_scored=len(f12), funded_lost_12m=round(100 * sum(x['fu_end'] == 'breach' for x in f12) / max(len(f12), 1), 1),
                paid_12m_median=q(sorted(x['paid'] for x in f12), .5))


def path(cfg, C, start, fee):
    setcfg(cfg); FP = F.FP; END = FP.pts(END_D); t = FP.pts(start); fees = paid = 0.0; ev = []
    while t < END:
        fees += fee; ch = FP.phase(C, True, t, False, END); ev.append(('challenge', str(FP.pday(t)), ch['status'], str(FP.pday(ch['t'])) if ch['t'] else None))
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(C, True, tf, True, END); p = sum(x for _, x in FP.PAYS); paid += p
        ev.append(('funded', str(FP.pday(tf)), fu['status'], str(FP.pday(fu['t'])) if fu['t'] else None, len(FP.PAYS), round(p)))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(challenges=int(fees // fee), fees=round(fees), payouts=round(paid), net=round(paid - fees), events=ev)


if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 11; OUT = dict(history={}, paths={}); P = H / 'OOS.json'
    for cost in (0.0, 0.04):
        nm = stream(cost); init(nm); tag = f'cost+{cost:.2f}R'
        for cn, cfg in CFGS.items():
            for C, fee in ((100000, 463), (25000, 232), (10000, 104)):
                for st in (date(2017, 1, 2), date(2020, 1, 2)): OUT['paths'][f'{tag} | {cn} | {C // 1000}k from {st.year}'] = path(cfg, C, st, fee)
            P.write_text(json.dumps(OUT, indent=1))
        with ProcessPoolExecutor(W, initializer=init, initargs=(nm,)) as ex:
            for cn, cfg in CFGS.items():
                for C in ((100000, 25000, 10000) if cost == 0 else (100000, 25000)):
                    res = list(ex.map(one, [(cfg, C, d) for d in STARTS], chunksize=16))
                    for lab, sel in (('all 2017-2021H1', res), ('starts 2017-2019', [x for x in res if x['start'] < '2020']), ('starts 2020-2021H1', [x for x in res if x['start'] >= '2020'])):
                        OUT['history'][f'{tag} | {cn} | {C // 1000}k | {lab}'] = summ(sel)
                    P.write_text(json.dumps(OUT, indent=1)); print(tag, cn, C, OUT['history'][f'{tag} | {cn} | {C // 1000}k | all 2017-2021H1'], flush=True)
    print('DONE')
