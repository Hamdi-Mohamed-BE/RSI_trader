"""Owner 2026-12-28: "find a best way to add Gold NightFollow into the current profile and Steady 12, my main idea replace the RSI VWAP".
Base streams = FTMO-native with FTMO swaps (FTMO vs Exness All EAs/INPUTS-NAT_FS_{CUR,STD}.json, STEPS S5). NightFollow lanes from the native FTMO-price runs with Best 1-Step 13 build.py lane()
(R from the initial stop, 5-minute marks from FTMO M1 closes, weekend / holiday flat cut, window 2022-01-03 -> 2026-12-15), FTMO commission $6 / lot RT.
RAW = Gold NightFollow Raw native (08:00 vs 16:00 NY, 1% stop, out 16:00); PICK = Gold NightFollow Optimization native (14:00 ref, 02:00 entry, 1.5% stop, 1R trail, out 14:00; not qualified).
Variants per profile: swap RSI VWAP -> RAW / PICK, add RAW / PICK (keep RSI VWAP). Sim = steps.py run() (FTMO 1-Step $100k guarded NEW_US2, 0.5% both phases, weekday starts 2022-01-03 ->
2025-12-15, paths from 2022 / 2024 / 2026). python study.py lanes | sims [workers]"""
import importlib.util, json, os, sys
from datetime import datetime, timezone, date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; FE = B / 'FTMO vs Exness All EAs 2026-12-26'; UTC = timezone.utc
LANES = {'nf-raw': B / 'Gold NightFollow Raw 2026-12-28', 'nf-pick': B / 'Gold NightFollow Optimization 2026-12-28'}
# 2026-12-28 owner: 'run profile sim with stage B version replacing RSI VWAP and find best way to add it' -> lane nf-B (stage B native: 1.5% stop, 1 daily-ATR trail from +0.5R)
LANES_B = {'nf-B': B / 'Gold NightFollow Optimization 2026-12-28/stageB'}
MODES_B = {'swap_rsi': {'xau-rsi-vwap'}, 'add': set(), 'swap_sel': {'us100-selective-orb-v3'}, 'swap_orbvp': {'orb-volume-profile-volume-confirmed'}}


def lanes(LANES=LANES, MODES=None, INFO='LANES.json'):
    s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)
    BD.T0 = datetime(2022, 1, 2, 23, tzinfo=UTC).timestamp(); BD.T1 = datetime(2026, 12, 14, 23, tzinfo=UTC).timestamp()
    s = importlib.util.spec_from_file_location('ns', FE / 'native_streams.py'); NS = importlib.util.module_from_spec(s); s.loader.exec_module(NS)
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = NS.bars('FTMO'); pos0 = BD.positions; info = {}
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = 'XAUUSD'
        return P
    BD.positions = positions
    for ea, folder in LANES.items():
        BD.H = folder; key = 'nw-XAUUSD.ftm2-MAIN-all'; BD.NAME = {key: ea}; cs, st, med = BD.lane(key, W, BR)
        for c in cs: c['unit_commission'] -= 6.0
        r = [BD.R(c) for c in cs]; info[ea] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), transform=st)
        (H / f'LANE-{ea}.json').write_text(json.dumps(cs, separators=(',', ':'))); print(ea, info[ea])
    # daily correlation with the profile lanes
    base = {p: json.loads((FE / f'INPUTS-NAT_FS_{p}.json').read_text()) for p in ('CUR', 'STD')}
    def daily(cs):
        d = {}
        for c in cs: k = datetime.fromtimestamp(c['cl'], UTC).date().isoformat(); d[k] = d.get(k, 0) + BD.R(c)
        return d
    for ea in LANES:
        L = daily(json.loads((H / f'LANE-{ea}.json').read_text()))
        for p, b in base.items():
            for who, cs in (('profile', b['candidates']), ('rsi', [c for c in b['candidates'] if c['ea'] == 'xau-rsi-vwap']), ('gold EAs', [c for c in b['candidates'] if c['symbol'] == 'XAUUSD'])):
                P = daily(cs); ks = sorted(set(L) | set(P)); x = np.array([L.get(k, 0) for k in ks]); y = np.array([P.get(k, 0) for k in ks]); info[f'corr {ea} vs {p} {who}'] = round(float(np.corrcoef(x, y)[0, 1]), 3)
    for p, b in base.items():
        for ea in LANES:
            L = json.loads((H / f'LANE-{ea}.json').read_text())
            for mode, drop in (MODES or {'swap': {'xau-rsi-vwap'}, 'add': set()}).items():
                cs = [c for c in b['candidates'] if c['ea'] not in drop] + L; cs.sort(key=lambda c: (c['op'], c['ea']))
                r = [BD.R(c) for c in cs]; e = np.cumsum([BD.R(c) for c in sorted(cs, key=lambda c: c['cl'])]); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]))
                nm = f'{p}_{mode}_{ea}'; info[nm] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_R=round(dd, 1))
                (H / f'INPUTS-{nm}.json').write_text(json.dumps({k: v for k, v in b.items() if k != 'candidates'} | dict(candidates=cs, _note=nm), separators=(',', ':')), encoding='utf-8')
        cs = b['candidates']; r = [BD.R(c) for c in cs]; e = np.cumsum([BD.R(c) for c in sorted(cs, key=lambda c: c['cl'])]); info[f'{p}_base'] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_R=round(float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e])), 1))
        (H / f'INPUTS-{p}_base.json').write_text(json.dumps(b, separators=(',', ':')), encoding='utf-8')
    (H / INFO).write_text(json.dumps(info, indent=1)); print(json.dumps({k: v for k, v in info.items() if not k.startswith('nf')}, indent=1))


def sims_b(W):   # steps.py copied here (H = this folder) and imported by name so the worker processes can unpickle its init
    sys.path.insert(0, str(H)); import steps as ST
    OUT = json.loads((H / 'STEPS.json').read_text()) if (H / 'STEPS.json').exists() else {}
    F22 = (date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1)), ('from2026', date(2026, 1, 1))))
    for p in ('CUR', 'STD'):
        ST.run(f'{p} base', f'{p}_base', 0.005, W, OUT, *F22)
        for ea in LANES_B:
            for mode in MODES_B: ST.run(f'{p} {mode} {ea}', f'{p}_{mode}_{ea}', 0.005, W, OUT, *F22)


def sims(W):
    s = importlib.util.spec_from_file_location('steps', FE / 'steps.py'); ST = importlib.util.module_from_spec(s); s.loader.exec_module(ST)
    ST.H = H; OUT = json.loads((H / 'STEPS.json').read_text()) if (H / 'STEPS.json').exists() else {}
    F22 = (date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1)), ('from2026', date(2026, 1, 1))))
    for p in ('CUR', 'STD'):
        ST.run(f'{p} base', f'{p}_base', 0.005, W, OUT, *F22)
        for ea in LANES:
            for mode in ('swap', 'add'): ST.run(f'{p} {mode} RSI VWAP -> {ea}' if mode == 'swap' else f'{p} add {ea}', f'{p}_{mode}_{ea}', 0.005, W, OUT, *F22)


if __name__ == '__main__':
    a = sys.argv[1]; w = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    if a == 'lanes': lanes()
    elif a == 'lanes_b': lanes(LANES_B, MODES_B, 'LANES_B.json')
    elif a == 'sims_b': sims_b(w)
    else: sims(w)
