import importlib.util, sys
from pathlib import Path
P = Path(__file__).resolve().parent; sys.path.insert(0, str(P.parent)); import engine as E0
s = importlib.util.spec_from_file_location('eb', P / 'engine.py'); EB = importlib.util.module_from_spec(s); s.loader.exec_module(EB)
D = E0.Data()
for b, a in ((dict(EB.RAW), dict(E0.RAW)), (dict(EB.RAW, TT='R1'), dict(E0.RAW, TRAIL=1)), (dict(EB.RAW, SL='P1.5', TT='R1', BE=1), dict(E0.RAW, SL='P1.5', TRAIL=1, BE=1))):
    x = E0.stats(EB.run(D, b)); y = E0.stats(E0.run(D, a)); print(x == y, x, y)
for tt in ('E5_20', 'E15_50', 'MA2', 'DA0.5'):
    for ta in (0, 1): print(tt, ta, E0.stats(EB.run(D, dict(EB.RAW, TT=tt, TA=ta))))
