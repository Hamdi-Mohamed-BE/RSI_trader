"""2026-12-30 owner "show me each profile we have results side by side": Current 12 (CUR_NEW stream = current 11-EA roster, FTMO prices) on FTMO 1-Step $25k,
same engine / starts as compare.py, its own one-click setting (0.5% both phases, open 2.5%, reserve 2.5%, 7/3 ON, 3x symbol cap). In-sample 2022-25 starts only. -> CUR25.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; OOS = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'
s = importlib.util.spec_from_file_location('cmp', OOS / 'compare.py'); CM = importlib.util.module_from_spec(s); sys.modules['cmp'] = CM; s.loader.exec_module(CM)
CFG = dict(RC=0.005, RF=0.005, OPEN=0.025, RES=0.025, LIM73=True, SYMM=3.0, SYMUS=0.02)
if __name__ == '__main__':
    a, b, _ = CM.WIN['IN']; starts = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
    with ProcessPoolExecutor(8, initializer=CM.init, initargs=('CMP_CUR_IN', 'IN')) as ex: res = list(ex.map(CM.one, [(CFG, d) for d in starts], chunksize=16))
    o = CM.summ(res); (H / 'CUR25.json').write_text(json.dumps(o, indent=1)); print(o)
