import importlib.util, sys
from pathlib import Path
H = Path(__file__).parent
def load(n, f):
    s = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
V1, V2 = load('v1', 'engine.v1.py'), load('v2', 'engine.py'); D1 = V1.Data(); D2 = V2.Data()
for c in (dict(V1.RAW, STOP=3), dict(V1.RAW, STOP=5, WKND=1, TREND=200), dict(V1.RAW, N=1, H=5, EARLY=1)):
    a = V1.stats(V1.run(D1, c)); b = V2.stats(V2.run(D2, dict(c, DEC=955, TP=0, TRAIL=0))); print(a == b, a, b)
for c in (dict(V2.RAW, TRAIL=2), dict(V2.RAW, TP=2, STOP=3), dict(V2.RAW, TRAIL=3, STOP=5, DEC=930)):
    print(c, V2.stats(V2.run(D2 if c['DEC'] == 955 else V2.Data(dec_min=c['DEC']), c)))
