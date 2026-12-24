"""2026-12-22 USDJPY London DI versions inside the installed 12-EA profile (same method as study.py stream for Nasdaq): lane() from native/uj_*, from 2020, weekend flat,
replaces the profile's usdjpy-london-open-momentum lane. Writes INPUTS-UJ_DION / UJ_DIOFF / UJ_NOF.json + UJ_PROFILE.json. Run from AAA EAs/EA store with uv (numpy)."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S
UJ = 'usdjpy-london-open-momentum'
BD = S.load('b13', S.B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = H; W = BD.load('wf', S.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
base = json.loads((S.B / 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CUR.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']
old = [c for c in base['candidates'] if c['ea'] == UJ]; rest = [c for c in base['candidates'] if c['ea'] != UJ]; out = dict(OLD_LANE=S.stats(old))
for tag, name in (('uj_dion', 'UJ_DION'), ('uj_dioff', 'UJ_DIOFF'), ('uj_nofilter', 'UJ_NOF')):
    BD.NAME[tag] = UJ; cs, st, med = BD.lane(tag, W, BR); cs = [c for c in cs if c['op'] >= t0]; out[name + '_LANE'] = dict(S.stats(cs), transform=st)
    x = sorted(rest + cs, key=lambda c: (c['op'], c['ea'])); out[name] = S.stats(x)
    (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; USDJPY London lane = fresh native {tag}'), separators=(',', ':')), encoding='utf-8')
a = {(c['op'], c['side']) for c in old}; b = {(c['op'], c['side']) for c in json.loads((H / 'INPUTS-UJ_DION.json').read_text())['candidates'] if c['ea'] == UJ}
out['parity_dion_vs_profile_lane'] = dict(profile=len(a), fresh=len(b), same=len(a & b))
(H / 'UJ_PROFILE.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
for k, v in out.items(): print(k, json.dumps({q: w for q, w in v.items() if q not in ('years', 'transform')}) if isinstance(v, dict) else v)
