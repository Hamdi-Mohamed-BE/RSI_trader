import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
D = E.Data()
for c in (E.RAW, dict(E.RAW, TRAIL=1, BE=1, TP=2), dict(E.RAW, ENT=120, EXIT=1015)):
    t = time.time(); E.run(D, c); print(round(time.time() - t, 3))
