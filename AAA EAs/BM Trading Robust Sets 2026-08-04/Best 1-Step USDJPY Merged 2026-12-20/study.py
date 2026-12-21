"""2026-12-20 owner: "create the merged EA ... once that done add to ftmo profile and run sim / remove RSI vwap, 3 way gold, orb volume profile confirmed from the profile and
add these one ... run that ftmo sim with that new profile vs current one".
Merged EA = USDJPY Range Breakouts Raw 2026-12-20/EA/USDJPY Range Merged.mq5 (G7 slot 'USDJPY Breakout NYC' + G8 slot 'USDJPY Breakout Daily'). Lanes from its native
profile-format runs (one slot per run, $100k, 0.5%, Model 4, 2019-01-01 -> 2026-12-15 excl.; PARITY_MERGED.json: identical to the separate G7 / G8 EAs, 1,997 / 1,776 trades),
built with the frozen Best 1-Step 13 Since 2019 2026-12-15/build.py lane() (same positions, 1R, 5-minute marks, weekend / holiday flat).
Profiles (sim history 2019-07-16 -> 2026-12-15, like the current-profile study):
  CUR   = current Best 1-Step, 12 EAs (= C13S stream)
  CURM  = CUR + merged EA, each slot at HALF the per-EA risk (the merged EA risks one EA's worth when both slots trade)
  NEWH  = CUR - XAU RSI VWAP - 3 Way Gold - ORB VP Volume Confirmed + merged EA (half per slot)   <- owner's new profile
  NEWF  = same as NEWH but each slot at the FULL per-EA risk (0.5% each)
  SWAP  = CUR - XAU RSI VWAP + the NYC slot (G7) alone at the full per-EA risk (option A)
  Owner 2026-12-20 "run all option and find the one that makes current profile better" (G7 only):
  ADDH  = CUR + G7 at HALF the per-EA risk (option B)          ADDF = CUR + G7 at the full per-EA risk
  G7ONLY = G7 alone on its own FTMO 1-Step account, guarded, 0.5% and 1.0% (option C)
  Owner 2026-12-20 "show me results if we add it as it's? and remove rsi vwap": MRSI = CUR - XAU RSI VWAP + merged EA as built (both slots, half each = InpSlotRiskFactor 0.5);
  MRSIF = same at full 0.5% per slot; MRSING / MRSIFNG = no guard.
  CURNG / ADDFNG = CUR / ADDF with NO guard (option D: the Exness no-guard profile; challenge sim only, FTMO rules + margin)
Half risk is modelled by doubling the lane's unit_risk (same trades, half the lots). The guard model then counts each slot's open risk at the full per-entry cap
(conservative: it can block other entries a little more often than the real EA would).
Engines: frozen sims.py of Best 1-Step 13 Since 2019 2026-12-15 (FTMO 1-Step guard as INSTALLED, $100k, every EA 0.5%, floor buffer OFF, REINSTALL funded, MC 2,000 paths).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers] | table"""
import importlib.util, json, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'; RAW = B / 'USDJPY Range Breakouts Raw 2026-12-20'
DROP = {'xau-rsi-vwap', '3-way-gold#930930101', 'orb-volume-profile-volume-confirmed'}
PROFILES = ('CUR', 'CURM', 'NEWH', 'NEWF', 'SWAP', 'ADDH', 'ADDF', 'G7ONLY', 'CURNG', 'ADDFNG', 'MRSI', 'MRSIF', 'MRSING', 'MRSIFNG')


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def streams():
    BD = load('b13', S13 / 'build.py'); BD.H = H; (H / 'native').mkdir(exist_ok=True)
    for slot, key in (('G7', 'usdjpy-breakout-nyc'), ('G8', 'usdjpy-breakout-daily')):
        dst = H / 'native' / key
        if not dst.exists(): shutil.copytree(RAW / 'native-profile' / f'nw-USDJPY-PROF_{slot}-all', dst)
        BD.NAME[key] = key
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars(); lanes = []; info = {}
    for key in ('usdjpy-breakout-nyc', 'usdjpy-breakout-daily'):
        cs, st, med = BD.lane(key, W, BR); r = [BD.R(c) for c in cs]
        info[key] = dict(trades=len(cs), r=round(sum(r), 1), pf=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), transform=st); lanes += cs; print(key, info[key])
    base = json.loads((S13 / 'INPUTS-C13S.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']
    lanes = [c for c in lanes if c['op'] >= t0]
    half = [dict(c, unit_risk=c['unit_risk'] * 2.0) for c in lanes]
    sets = dict(CUR=base['candidates'], CURM=base['candidates'] + half, NEWH=[c for c in base['candidates'] if c['ea'] not in DROP] + half,
                NEWF=[c for c in base['candidates'] if c['ea'] not in DROP] + lanes,
                SWAP=[c for c in base['candidates'] if c['ea'] != 'xau-rsi-vwap'] + [c for c in lanes if c['ea'] == 'usdjpy-breakout-nyc'],
                ADDH=base['candidates'] + [c for c in half if c['ea'] == 'usdjpy-breakout-nyc'], ADDF=base['candidates'] + [c for c in lanes if c['ea'] == 'usdjpy-breakout-nyc'],
                G7ONLY=[c for c in lanes if c['ea'] == 'usdjpy-breakout-nyc'])
    sets.update(MRSI=[c for c in base['candidates'] if c['ea'] != 'xau-rsi-vwap'] + half, MRSIF=[c for c in base['candidates'] if c['ea'] != 'xau-rsi-vwap'] + lanes)
    sets.update(CURNG=sets['CUR'], ADDFNG=sets['ADDF'], MRSING=sets['MRSI'], MRSIFNG=sets['MRSIF'])
    for k, cs in sets.items():
        cs = sorted(cs, key=lambda c: (c['op'], c['ea'])); d = dict(base, candidates=cs, _note=base['_note'] + f'; 2026-12-20 profile {k} (Best 1-Step USDJPY Merged 2026-12-20/study.py)')
        (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8'); print(k, len(cs), 'trades', sorted({c['ea'] for c in cs}))
    (H / 'LANES.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def job(j):
    kind, name, risk = j; SM = load('s13', S13 / 'sims.py'); SM.H = H; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); S.CANDIDATES[name]['risks'] = (risk,)
    if kind == 'ch': F1.main(name, risk)
    else: g.engines = lambda: (S, F1); g.funded(name, risk, 'REINSTALL')
    return j


JOBS = [(k, p, '0.50') for p in PROFILES if not p.endswith('NG') for k in ('ch', 'fu')] + [('ch', p, '0.50') for p in PROFILES if p.endswith('NG')] + [('ch', 'G7ONLY', '1.00'), ('fu', 'G7ONLY', '1.00')]


def sims(workers):
    todo = [j for j in JOBS if not (H / (f'F1P-{j[1]}-{j[2]}.json' if j[0] == 'ch' else f'F1F-{j[1]}-{j[2]}-REINSTALL.json')).exists()]
    print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
