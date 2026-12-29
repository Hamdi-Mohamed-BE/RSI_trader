"""Owner 2026-12-30: P5 rule (close another EA's open trade at >= +0.5R to make room) but ONLY Morning Momentum, Overnight Bias ORB and NEB may trigger it; they never close
each other; victims = any other EA in profit >= 0.5R, lowest P5 dev-mean-R rank first. Compared with P0 installed and P5 all-EA.
Stream since 2020 (S20_STDNAS): 2020 = O17 Steady 13 + Nasdaq 5M S8 (FTMO gold / USDJPY / BTC prices, Dukascopy US100; INPUTS-O17_STDNAS_S8.json),
2021 = Exness hybrid HYB_STD + HYB_CUR Nasdaq lane (FTMO 2021 gold bars / USDJPY spread are bad, FTMO US100 starts 2021-09), 2022-01-03 -> = INPUTS-STD_OLD_NAS.json (FTMO).
uv run --with numpy python "<this>" -> P5_THREE.json"""
import importlib.util, json, sys
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent; FX = H.parent / 'FTMO vs Exness All EAs 2026-12-26'
s = importlib.util.spec_from_file_location('p5c', H / 'p5checks.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
THREE = ('twin-mom', 'overnight-bias-orb', 'viewer-ndq-nx')
S20 = H / 'INPUTS-S20_STDNAS.json'
if not S20.exists():
    t21, t22 = 1609459200, 1641164400
    o = json.loads((H / 'INPUTS-O17_STDNAS_S8.json').read_text())['candidates']; a = json.loads((FX / 'INPUTS-HYB_STD.json').read_text())['candidates']
    b = json.loads((FX / 'INPUTS-HYB_CUR.json').read_text())['candidates']; n = json.loads((C.SRC / 'INPUTS-STD_OLD_NAS.json').read_text())
    c20 = [dict(x, id='o17-' + str(x['id'])) for x in o if 1577836800 <= x['op'] < t21]
    c21 = [dict(x, id='h21-' + str(x['id'])) for x in a + [y for y in b if y['ea'] == 'nasdaq-5m-candle-momentum'] if t21 <= x['op'] < t22]
    cand = sorted(c20 + c21 + n['candidates'], key=lambda x: x['op']); assert len({x['id'] for x in cand}) == len(cand)
    S20.write_text(json.dumps(dict(year_begin_epoch=1577833200.0, year_end_exclusive_epoch=n['year_end_exclusive_epoch'], window=['2020-01-01', '2026-12-15'],
                                   _note=f'S20: 2020 O17 FTMO/Dukascopy ({len(c20)}) + 2021 Exness hybrid ({len(c21)}) + 2022- STD_OLD_NAS FTMO ({len(n["candidates"])})', candidates=cand), separators=(',', ':')))
GATE = ("                if PMODE >= 0 and risk > room + 1e-7:\n", "                if PMODE >= 0 and (not ONLY or c['ea'] in ONLY) and risk > room + 1e-7:\n")
C.PP = [(a, b.replace(*GATE)) for a, b in C.PP]; assert GATE[1] in C.PP[1][1]
base = C.RANK['dev mean R (P5)']; C.RANK['three only'] = {k: (100.0 if k in THREE else v) for k, v in base.items()}
_init = C.init
def init(job):
    stream, rank = job; _init((stream, rank, True)); FP = C.F.FP; FP.ONLY = THREE if rank == 'three only' else ()
    FP.SIM_START, FP.END = date(2019, 12, 31), date(2026, 12, 15)
C.init = init
def one(d): return C.one(d)
def path(d): return C.path(d)
if __name__ == '__main__':
    P = H / 'P5_THREE.json'; out = json.loads(P.read_text()) if P.exists() else {}
    for lab, rank in (('P0 installed', None), ('P5 all EAs', 'dev mean R (P5)'), ('P5 three only', 'three only')):
        if lab in out: continue
        with C.ProcessPoolExecutor(8, initializer=init, initargs=(('S20_STDNAS', rank),)) as ex:
            res = list(ex.map(one, C.days(date(2020, 1, 2), date(2025, 12, 15)), chunksize=20))
            pth = {str(p): ex.submit(path, p).result() for p in (date(2020, 1, 2), date(2022, 1, 3), date(2026, 1, 1))}
        out[lab] = {'starts 2020-25': C.summ(res), 'starts 2020-21': C.summ([x for x in res if x['start'] < '2022']), 'starts 2022-25': C.summ([x for x in res if x['start'] >= '2022']), 'paths': pth}
        P.write_text(json.dumps(out, indent=1)); print(lab, json.dumps({k: v for k, v in out[lab].items() if k != 'paths'}), {k: {a: b for a, b in v.items() if a != 'events'} for k, v in pth.items()}, flush=True)
