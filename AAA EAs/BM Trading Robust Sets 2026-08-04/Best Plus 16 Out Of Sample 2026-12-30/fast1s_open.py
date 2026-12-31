"""Owner 2026-12-31 "faster version" BATs: FTMO 1-Step challenge risk 0.25-1.0% (open 2.5% / reserve 2.5% / no 7-3 as installed), funded stays 0.20%.
Same engine as compare.py (guard NEW_US2, trailing floor, $25k). IN = 2022-25 starts, OOS = 2020-21 starts (unseen). -> FAST1S_OPEN.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import compare as CP


def main():
    out = {}; ST = CP.streams()
    for w in ('IN', 'OOS'):
        a, b, _ = CP.WIN[w]; ss = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
        with ProcessPoolExecutor(11, initializer=CP.init, initargs=(ST[('BP18', w)], w)) as ex:
            for r, oc in ((.004, .035), (.005, .035), (.005, .05), (.0075, .05), (.004, 0.0), (.005, 0.0)):
                res = list(ex.map(CP.one, [(dict(CP.P1, RC=r, OPEN=oc if oc else 9.0), d) for d in ss], chunksize=16)); n = len(res); pd_ = [x['pass_days'] for x in res if x['ch'] == 'passed']
                sm = dict(pass_30=round(100 * sum(d <= 30 for d in pd_) / n, 1), pass_60=round(100 * sum(d <= 60 for d in pd_) / n, 1), pass_any=round(100 * len(pd_) / n, 1),
                          lost=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), median_days=int(np.median(pd_)) if pd_ else None, funded_lost_12m=CP.summ(res)['funded_lost_12m'])
                k = f'BP18 {w} {r*100:.2f}% open {oc*100:.1f}%'; out[k] = sm; print(k, sm, flush=True)
    (H / 'FAST1S_OPEN.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main()
