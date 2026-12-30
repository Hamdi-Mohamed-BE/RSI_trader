"""2026-12-30 owner: "finish the gap block and test it and once approved update the profiles". Rebuilds ONLY the guarded firm packages + installers + BAT folders
(build.py build(prof) with each profile module's build_noguard skipped: the no-guard packages have no guard and stay byte-identical).
python gap_rebuild.py CUR STD PLS PA PB AGG"""
import importlib.util, sys
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('firm_build', H / 'build.py'); FB = importlib.util.module_from_spec(s); s.loader.exec_module(FB)
_load = FB.load


def load2(name, path):
    m = _load(name, path)
    if name.startswith('profile_') and hasattr(m, 'build_noguard'): m.build_noguard = lambda *a, **k: print('no-guard package kept as is:', name, flush=True)
    return m


FB.load = load2
for prof in sys.argv[1:]: FB.build(prof)
