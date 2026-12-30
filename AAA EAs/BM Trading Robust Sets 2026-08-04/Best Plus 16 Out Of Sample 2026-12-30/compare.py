"""Owner 2026-12-30: "what is the best option to run on a 25k account? when do I pass, when is the first payout and how much?" + "remove BTC breakout, will it make it better?
also removing all EAs that made less than 40R in 2022-2026, will it help?"  FTMO 1-Step $25k (fee ~$232), same engine as search.py / sim.py (guard NEW_US2, trailing floor, payout every 30 d).
Profiles (streams filtered from the same lanes):
  BP18   Best Plus 16 as built (18 charts)              BP17  minus BTC Gold Breakout          BP15  only EAs with >= 40R in 2022-2026 (minus BTC, Donchian, EMA3)
  STD    Steady 12 one-click (14 charts, 0.5%, no 7/3)   [its own installed setting]
Best Plus variants use the one-click BATs: 0.25% challenge / 0.20% funded, open 2.5%, reserve 2.5%, no 7/3.
Windows: IN = starts 2022-01-03 -> 2025-12-15 on INPUTS-P18 / STD_OLD_NAS (FTMO prices; in-sample: roster + risks were picked here)
         OOS = starts 2020-01-02 -> 2021-06-30 on INPUTS-BP16OOS / STDOOS (2020-2021 data, end 2022-01-03; never used to pick roster or risk).
Per start: challenge (<= 365 d inside the data), then funded 12 months (scored only when the 12 months fit), payouts every 30 d. Reported: pass <= 60 / 180 d, challenges lost,
median days to pass, first payout day (from the start) and amount, paid in the first 12 funded months, funded lost in 12 months. -> COMPARE25.json"""
import importlib.util, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; DAY = 86400; BPF = H.parent / 'Best Plus 16 18 FTMO Sim 2026-12-30'; PSN = H.parent / 'Profiles Swap NightFollow 2026-12-29'
s = importlib.util.spec_from_file_location('srch', BPF / 'search.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
P1 = dict(RC=0.0025, RF=0.002, OPEN=0.025, RES=0.025, LIM73=False, SYMM=3.0, SYMUS=0.02); STDC = dict(RC=0.005, RF=0.005, OPEN=0.025, RES=0.025, LIM73=False, SYMM=3.0, SYMUS=0.02)
DROP = {'BP18': set(), 'BP17': {'btc-gold-breakout-ql'}, 'BP15': {'btc-gold-breakout-ql', 'donchian-scalper-xau', 'ema3'}}
WIN = {'IN': (date(2022, 1, 3), date(2025, 12, 15), date(2026, 12, 15)), 'OOS': (date(2020, 1, 2), date(2021, 6, 30), date(2022, 1, 3))}
C, FEE = 25000, 232
F = None; CUR = None


def streams():
    out = {}
    src = {('BP', 'IN'): BPF / 'INPUTS-P18.json', ('BP', 'OOS'): H / 'INPUTS-BP16OOS.json', ('STD', 'IN'): PSN / 'INPUTS-STD_OLD_NAS.json', ('STD', 'OOS'): H / 'INPUTS-STDOOS.json'}
    for (fam, w), p in src.items():
        d = json.loads(p.read_text())
        for nm in (DROP if fam == 'BP' else {'STD': set()}):
            name = f'CMP_{nm}_{w}'; f = H / f'INPUTS-{name}.json'
            if not f.exists(): f.write_text(json.dumps(dict(d, candidates=[c for c in d['candidates'] if c['ea'] not in DROP.get(nm, set())])), encoding='utf-8')
            out[(nm, w)] = name
    return out


def init(name, w):
    global F, CUR
    sp = importlib.util.spec_from_file_location('bps_sim', S.BPS / 'sim.py'); SIM = importlib.util.module_from_spec(sp); sp.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + S.XP; F = SIM.setup(name, 0, 0); FP = F.FP; FP.TRAIL = True; FP.CURR = 0.005
    FP.SIM_START, FP.END = date(2016, 12, 31), WIN[w][2]; FP.load(); CUR = w
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURR / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    pend0 = FP.PEND; FP.GBLOT = GBLOT; FP.PEND = lambda t, c, live, bal: tuple(v * FP.CURR / 0.005 for v in pend0(t, c, live, bal)); S.F = F


def one(a):
    cfg, d = a; FP = F.FP; FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    for k, v in cfg.items(): setattr(FP, k, v)
    END = FP.pts(WIN[CUR][2]); t0 = FP.pts(d); ch = FP.phase(C, True, t0, False, min(END, t0 + 365 * DAY)); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 365 * DAY, END); FP.PAYS = []
    fu = FP.phase(C, True, tf, True, tend)
    out.update(full12=tf + 365 * DAY <= END, fu=fu['status'], pays=[((FP.pday(x) - d).days + 1, round(p)) for x, p in FP.PAYS]); return out


def summ(res):
    n = len(res); q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))] if xs else None  # noqa: E731
    ps = [x['pass_days'] for x in res if x['ch'] == 'passed']; f12 = [x for x in res if x['ch'] == 'passed' and x['full12']]
    p1 = [x['pays'][0] for x in res if x.get('pays')]
    return dict(starts=n, pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1),
                challenges_lost=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), pass_days_q=[q(ps, p) for p in (.25, .5, .75)],
                first_payout_day_q=[q([x[0] for x in p1], p) for p in (.25, .5, .75)], first_payout_usd_q=[q([x[1] for x in p1], p) for p in (.25, .5, .75)],
                funded_scored=len(f12), funded_lost_12m=round(100 * sum(x['fu'] == 'breach' for x in f12) / max(len(f12), 1), 1),
                paid_12m_q=[q([sum(v for _, v in x['pays']) for x in f12], p) for p in (.1, .5, .9)])


if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 11; ST = streams(); P = H / 'COMPARE25.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    for (nm, w), sname in ST.items():
        key = f'{nm} {w}'
        if key in OUT: continue
        a, b, _ = WIN[w]; starts = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
        with ProcessPoolExecutor(W, initializer=init, initargs=(sname, w)) as ex: res = list(ex.map(one, [(STDC if nm == 'STD' else P1, d) for d in starts], chunksize=16))
        OUT[key] = summ(res); P.write_text(json.dumps(OUT, indent=1)); print(key, OUT[key], flush=True)
    print('DONE')
