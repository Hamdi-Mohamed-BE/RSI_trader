"""Owner 2026-12-30: Best Plus 16 one-click with the new guard rules (non-US100 symbol cap 1.25% of balance, was 3x the trade risk; US100 2%; every pending buy + sell pair
counts once - the engine already modelled the pairs once) -> "running this version when do I expect the pass day and payout?"
Same engine / windows / starts as ../Best Plus 16 Out Of Sample 2026-12-30/compare.py (FTMO 1-Step $25k, fee $232, 0.25% challenge / 0.20% funded, open 2.5%, reserve 2.5%,
no 7/3, trailing floor, payout every 30 d). OLD = installed until today, NEW = SYMX 1.25%. -> NEWCAPS.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; OOS = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'
s = importlib.util.spec_from_file_location('cmp', OOS / 'compare.py'); CM = importlib.util.module_from_spec(s); sys.modules['cmp'] = CM; s.loader.exec_module(CM)
CM.S.XP = CM.S.XP + [("(SYMUS * bal if (US2 and c['symbol'] == 'USTEC') else SYMM * cap)",
                      "(SYMUS * bal if (US2 and c['symbol'] == 'USTEC') else (SYMX * bal if SYMX > 0 else SYMM * cap))")]
CFG = {'OLD': dict(CM.P1, SYMX=0.0), 'NEW': dict(CM.P1, SYMX=0.0125), 'X4': dict(CM.P1, SYMM=4.0, SYMX=0.0)}   # X4 2026-12-30 owner: 'what about 4x only'
STREAM = {'IN': 'CMP_BP18_IN', 'OOS': 'CMP_BP18_OOS'}

if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 11; P = H / 'NEWCAPS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    for w, sname in STREAM.items():
        for k, cfg in CFG.items():
            key = f'{k} {w}'
            if key in OUT: continue
            a, b, _ = CM.WIN[w]; starts = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
            with ProcessPoolExecutor(W, initializer=CM.init, initargs=(sname, w)) as ex: res = list(ex.map(CM.one, [(cfg, d) for d in starts], chunksize=16))
            OUT[key] = CM.summ(res); P.write_text(json.dumps(OUT, indent=1)); print(key, OUT[key], flush=True)
    print('DONE')
