"""Daily balance trace for the 1-Step path (compare.py one-click engine): adds TRACE rows (t, bal, open positions, best-day rule ok, cycle start) at each day event."""
import builtins, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
A0 = "            hwm = max(hwm, bal); anchor = bal; latch = False; ent = losses = 0\n            if funded and t >= cycle_ok_from"
B0 = "            hwm = max(hwm, bal); anchor = bal; latch = False; ent = losses = 0\n            TRACE.append((t, bal, len(live), best_ok(), funded, t >= cycle_ok_from))\n            if funded and t >= cycle_ok_from"
_oc = builtins.compile
def _hook(s, f, m, *a, **k):
    if f == 'phase' and A0 in s: assert s.count(A0) == 1; s = s.replace(A0, B0)
    return _oc(s, f, m, *a, **k)
builtins.compile = _hook
import paths as P
