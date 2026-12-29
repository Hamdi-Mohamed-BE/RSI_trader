import importlib.util
from pathlib import Path
H = Path(__file__).resolve().parent
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
B = load('firm_build', H / 'build.py'); ST = load('profile_steady', H / 'profile_steady.py')
ST.build_guarded(); B.build('STD', False)
