"""Same as expect2027.py for FTMO 1-Step $25k (one-click 0.25% challenge / 0.20% funded, installed guard model = compare.py), so 1-Step and 2-Step sit side by side
on the same three start windows. Paid = rewards inside 365 days of buying, fee not subtracted. -> EXPECT2027_1S.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import compare as CP, ftmo2step as F2, expect2027 as X
if __name__ == '__main__':
    ST = CP.streams(); out = {}
    for lab, w, a, b in (('2017-19 (never used)', 'OOS', date(2017, 1, 2), date(2019, 12, 31)), ('2020-21 (OOS)', 'OOS', date(2020, 1, 2), date(2021, 6, 30)), ('2022-25 (search years)', 'IN', date(2022, 1, 3), date(2025, 12, 15))):
        with ProcessPoolExecutor(11, initializer=CP.init, initargs=(ST[('BP18', w)], w)) as ex:
            res = list(ex.map(CP.one, [(CP.P1, date.fromisoformat(s)) for s in F2.starts(a, b)], chunksize=16))
        for r in res: r['ch'] = {'passed': 'passed', 'breach': 'breach'}.get(r['ch'], 'breach' if r['ch'] in ('failed', 'lost') else 'open'); r['fu'] = r.get('fu')
        out[lab] = s = X.sm(res); print(lab, s, flush=True)
    (H / 'EXPECT2027_1S.json').write_text(json.dumps(out, indent=1))
