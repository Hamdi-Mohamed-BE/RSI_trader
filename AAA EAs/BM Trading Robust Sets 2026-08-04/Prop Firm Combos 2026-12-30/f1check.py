import sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from concurrent.futures import ProcessPoolExecutor
import ftmo1_25 as ftmo1, stats25 as S
def init(st, size): ftmo1.SIZE = size; ftmo1.init(st)
def f1(x): return S.f1(x)
if __name__ == '__main__':
    for st in ('STD', 'STD_NO'):
        for size in (25000, 100000):
            with ProcessPoolExecutor(8, initializer=init, initargs=(st, size)) as ex: print(st, size, S.summ(list(ex.map(f1, S.SETS['2024-25'], chunksize=8)), size), flush=True)
