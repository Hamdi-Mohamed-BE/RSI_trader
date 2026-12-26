"""Owner 2026-12-26: Nasdaq 5M with a 0.75R target (TP0.75_FLAT native run: fixed 0.75R target, no trail, flat 15:55 NY) on Topstep, ALWAYS 1 MNQ per trade.
Same streams / engine as topstep_all.py; only sizing changed (1 contract, no budget). Compared with the installed version (CUR_FLAT) at 1 MNQ.
Payout paths: standard = max allowed each time; standard-keep = never below a $2,000 cushion; consistency(-keep). -> ONE_MNQ.json"""
import importlib.util, inspect, json, statistics, sys
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('ta', H / 'topstep_all.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); TS = M.TS
src = inspect.getsource(TS.day_rows).replace("def day_rows(", "def day_rows1(")
a = """        n = int(budget // r['unit'])
        if n == 0: n = 1 if r['unit'] <= 1.5 * budget else 0
"""
assert src.count(a) == 1; src = src.replace(a, "        n = int(budget)\n"); exec(src, TS.__dict__)


def full(xr, i, P, path, keep):
    r = TS.xfa(xr, i, P, path, False, keep=keep); return r


if __name__ == '__main__':
    S = M.streams(); OUT = {}
    for k in ('n5-TP0.75_FLAT', 'n5-CUR_FLAT'):
        p = H / f'_tmp1-{k}.json'; p.write_text(json.dumps(dict(candidates=S[k]))); TS.SRC = p; T, info = TS.trades(); p.unlink()
        for size in ('50K', '100K', '150K'):
            P = TS.SIZES[size]
            for stress in (False, True):
                rows, _ = TS.day_rows1(T, 1, P['cap'], P['dll'], stress)
                for dll in (False, True):
                    key = f"{k}|{size}|1MNQ|{'DLL' if dll else 'noDLL'}|{'stress' if stress else 'base'}"; rec = {}
                    for sg, (a0, b0) in M.SEGS.items():
                        idx = [i for i, d in enumerate(TS.ALL) if date.fromisoformat(a0) <= d < date.fromisoformat(b0)]
                        C = [TS.combine(rows, i, P, dll) for i in idx]; rec[f'combine|{sg}'] = TS.summ_c(C)
                        for path in ('standard', 'consistency'):
                            for kp, kv in (('', 0.0), ('-keep', P['mll'])):
                                X = [TS.xfa(rows, i, P, path, dll, keep=kv) for i in idx]; sm = TS.summ_x(X)
                                fa = [x['first_amt'] if 'first_amt' in x else None for x in X]
                                rec[f'xfa {path}{kp}|{sg}'] = sm
                    OUT[key] = rec
                    c = rec['combine|all']; x = rec['xfa standard-keep|all']
                    print(key, 'C', c, '| X keep', x, flush=True)
    (H / 'ONE_MNQ.json').write_text(json.dumps(OUT, indent=1, default=str), encoding='utf-8'); print('saved')
