"""BTC optimisation of Gold Breakout QL + Noise Band (PLAN.md, frozen first). Native MT5 Model 1 on Exness BTCUSD, Aggressive package wrapper EX5s, only inputs / timeframe change.
python opt.py search <ea> | final <ea>   (ea = gb | nb). Search runs end 2024-12-24 (development + validation); OOS only in 'final'."""
import hashlib, importlib.util, itertools, json, os, shutil, statistics, sys
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Aggressive'; RAWDIR = B / 'Aggressive EAs On BTC 2026-12-25'
START, VAL0, OOS0, END = '2020-01-01', '2023-12-24', '2024-12-24', '2026-12-24'
TFN = {'M15': 15, 'M30': 30, 'H1': 60}
KEY = {'gb': 'gold-breakout-ql', 'nb': 'noise-band-nasdaq'}
# factor -> list of levels; level = (label, tf or None, {input: value})
F = {'gb': {
    'tf': [('M15', 'M15', dict(InpChannelBars='600', InpDirBars='576')), ('H1', 'H1', dict(InpChannelBars='150', InpDirBars='144'))],
    'channel': [('ch96', None, dict(InpChannelBars='96')), ('ch192', None, dict(InpChannelBars='192')), ('ch480', None, dict(InpChannelBars='480'))],
    'stop': [('sl3', None, dict(InpStopATR='3.0')), ('sl4', None, dict(InpStopATR='4.0')), ('sl7', None, dict(InpStopATR='7.0'))],
    'target': [('tp0', None, dict(InpTargetATR='0.0')), ('tp7.5', None, dict(InpTargetATR='7.5')), ('tp20', None, dict(InpTargetATR='20.0'))],
    'trail': [('tr1.5', None, dict(InpTrailATR='1.5')), ('tr4', None, dict(InpTrailATR='4.0')), ('trnone', None, dict(InpTrailMode='0')), ('tr_after1', None, dict(InpTrailMode='2', InpTrailStartATR='1.0'))],
    'flat': [('noflat', None, dict(InpDailyFlat='false')), ('noflat24h', None, dict(InpDailyFlat='false', InpFirstEntryHour='0', InpLastEntryHour='24'))],
    'mode': [('trend', None, dict(InpTogether='false', InpSide='0', InpD1Trend='false')), ('trendD1', None, dict(InpTogether='false', InpSide='0', InpD1Trend='true'))],
    'perday': [('max1', None, dict(InpMaxPerDay='1')), ('maxinf', None, dict(InpMaxPerDay='0'))]},
    'nb': {
    'tf': [('M30', 'M30', dict(InpRangeBars='56')), ('M15', 'M15', dict(InpRangeBars='112'))],
    'ref': [('ref480', None, dict(InpRefMin='480')), ('ref600', None, dict(InpRefMin='600', InpFirstCheckMin='660')), ('ref0', None, dict(InpRefMin='0'))],
    'checks': [('chk10-15', None, dict(InpLastCheckMin='900')), ('chk11-13', None, dict(InpFirstCheckMin='660')), ('chk10-20', None, dict(InpLastCheckMin='1200', InpFlatMin='1380'))],
    'flat': [('flat20', None, dict(InpFlatMin='1200')), ('flat23', None, dict(InpFlatMin='1380'))],
    'k': [('k1.0', None, dict(InpK='1.0')), ('k1.2', None, dict(InpK='1.2')), ('k1.7', None, dict(InpK='1.7')), ('k2.0', None, dict(InpK='2.0'))],
    'range': [('rb14', None, dict(InpRangeBars='14')), ('rb56', None, dict(InpRangeBars='56'))],
    'stop': [('sm0.5', None, dict(InpStopMult='0.5')), ('sm1.5', None, dict(InpStopMult='1.5'))],
    'target': [('tp1', None, dict(InpTargetR='1.0')), ('tp3', None, dict(InpTargetR='3.0')), ('tp0', None, dict(InpTargetR='0.0'))],
    'trail': [('trail1', None, dict(InpTrail='true', InpTrailStartR='1.0')), ('trail1tp0', None, dict(InpTrail='true', InpTrailStartR='1.0', InpTargetR='0.0'))]}}
# numeric ladders for the plateau stage (ordered levels incl. raw)
LAD = {'gb': {'InpChannelBars': ['96', '192', '300', '480'], 'InpStopATR': ['3.0', '4.0', '5.0', '7.0'], 'InpTargetATR': ['7.5', '12.5', '20.0'], 'InpTrailATR': ['1.5', '2.5', '4.0']},
       'nb': {'InpK': ['1.0', '1.2', '1.4', '1.7', '2.0'], 'InpRangeBars': ['14', '28', '56'], 'InpStopMult': ['0.5', '1.0', '1.5'], 'InpTargetR': ['1.0', '2.0', '3.0']}}


def entry(ea): return next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == KEY[ea])


def harness():
    s = importlib.util.spec_from_file_location('r', RAWDIR / 'run.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); b = m.harness()
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def cfg_id(tf, inp): return hashlib.sha1(json.dumps([tf, sorted(inp.items())]).encode()).hexdigest()[:10]


def run(ea, tf, over, start=START, end=OOS0, tag='s'):
    e = entry(ea); inp = dict(e['inputs'], **over, InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    cid = cfg_id(tf, over); name = f'{ea}-{tag}-{cid}'; final = H / 'native' / name
    if (final / 'trades.json.gz').exists(): return name
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxBTCOpt'; dest.mkdir(parents=True, exist_ok=True)
    fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
    b.CONFIG.update(model=1, end_date=end.replace('-', '.'), periods={'p': start.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                    profile='Calyx Research Empty', timeout_seconds=7200, period=tf, expert_dir='CalyxBTCOpt', expert_file=fn, controls={}, common_inputs={},
                    variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
    try: b.run_case('BTCUSD', name, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    s = H / 'native' / f'nw-BTCUSD-{name}-p'
    if s.exists(): shutil.move(str(s), str(final))
    (final / 'config.json').write_text(json.dumps(dict(ea=ea, tf=tf, over=over, start=start, end=end), indent=1), encoding='utf-8') if final.exists() else None
    return name


_BD = None
def ledger(name):
    global _BD
    if _BD is None:
        s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); _BD = importlib.util.module_from_spec(s); s.loader.exec_module(_BD)
    _BD.H = H; P = _BD.positions(name); v = [_BD.ppl(p) for p in P]; pos = [x for x in v if x and x > 0]
    if not pos: return []
    med = statistics.median(pos); out = []
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        out.append((p['op'], (p['gross'] + p['com'] + p['swap']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
    return out


from datetime import datetime, timezone
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def stats(L, a, b):
    x = [r for e, r in L if ep(a) <= e < ep(b)]; mo = (ep(b) - ep(a)) / 86400 / 30.4375
    if not x: return dict(trades=0, per_month=0, R=0.0, PF=None, dd=0.0, rdd=-9)
    v = np.array(x); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); pf = float(v[v > 0].sum() / -v[v < 0].sum()) if (v < 0).any() else 99
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 30.44, 2), R=round(float(v.sum()), 1), PF=round(pf, 2), win=round(100 * float((v > 0).mean()), 1),
                dd=round(dd, 1), rdd=round(float(v.sum()) / max(dd, 1.0), 2))


def score(L):
    d = stats(L, START, VAL0)
    ok = d['R'] > 0 and (d['PF'] or 0) >= 1.15 and d['per_month'] >= 2
    return (d['rdd'], d['R']) if ok else (-99, d['R'])


def merge(*levels):
    tf = None; over = {}
    for lab, t, o in levels:
        tf = t or tf; over.update(o)
    return tf, over


def search(ea):
    e = entry(ea); raw_tf = {30: 'M30', 60: 'H1', 15: 'M15'}[int(e['period'])]; R = {}
    def go(label, tf, over):
        tf = tf or raw_tf; n = run(ea, tf, over); L = ledger(n); R[label] = dict(name=n, tf=tf, over=over, L=L, dev=stats(L, START, VAL0), val=stats(L, VAL0, OOS0), score=score(L))
        print(f"{label:40s} dev {R[label]['dev']} | val R {R[label]['val']['R']} rdd {R[label]['val']['rdd']} | score {R[label]['score']}", flush=True)
    go('RAW', None, {})
    # Stage A
    best = {}
    for fac, levels in F[ea].items():
        for lv in levels: go(f'A:{fac}={lv[0]}', lv[1], lv[2])
        top = max(levels, key=lambda lv: R[f'A:{fac}={lv[0]}']['score']); best[fac] = (top, R[f'A:{fac}={top[0]}']['score'])
    imp = sorted([f for f in best if best[f][1] > R['RAW']['score']], key=lambda f: best[f][1], reverse=True)[:5]
    print('Stage B factors', [(f, best[f][0][0], best[f][1]) for f in imp], flush=True)
    # Stage B
    for mask in itertools.product((0, 1), repeat=len(imp)):
        if sum(mask) < 2: continue
        lv = [best[f][0] for f, m in zip(imp, mask) if m]; tf, over = merge(*lv); go('B:' + '+'.join(l[0] for l in lv), tf, over)
    # Stage C plateau around the 3 best
    top3 = sorted(R, key=lambda k: R[k]['score'], reverse=True)[:3]; neigh = {}
    for k in top3:
        neigh[k] = []
        for inp, lad in LAD[ea].items():
            cur = R[k]['over'].get(inp, entry(ea)['inputs'].get(inp))
            if cur not in lad:
                # timeframe-scaled channel / range bars: neighbours = x0.67 / x1.5 of the current value
                try: c = float(cur)
                except (TypeError, ValueError): continue
                nb = [str(int(round(c * 0.67))), str(int(round(c * 1.5)))] if inp in ('InpChannelBars', 'InpRangeBars') else []
            else:
                i = lad.index(cur); nb = [lad[j] for j in (i - 1, i + 1) if 0 <= j < len(lad)]
            for v in nb:
                over = dict(R[k]['over'], **{inp: v}); lab = f'C:{k}|{inp}={v}'; go(lab, R[k]['tf'], over); neigh[k].append(lab)
    plate = {k: round(100 * sum(R[n]['dev']['R'] > 0 for n in neigh[k]) / max(1, len(neigh[k])), 1) for k in top3}
    ok = [k for k in top3 if plate[k] >= 70 and R[k]['score'][0] > -99]
    pick = max(ok, key=lambda k: R[k]['score']) if ok else None
    out = dict(ea=ea, configs={k: {a: b for a, b in v.items() if a != 'L'} for k, v in R.items()}, top3=top3, plateau=plate, pick=pick)
    if pick:
        p, r = R[pick], R['RAW']; out['validation_gate'] = dict(pick_val=p['val'], raw_val=r['val'], passed=p['val']['R'] > 0 and p['val']['rdd'] > r['val']['rdd'])
        # walk-forward on every config (neighbours = Stage C neighbours where known)
        RB = importlib.util.spec_from_file_location('rb', B.parent / 'Calyx Research Pipeline/robustness.py'); rb = importlib.util.module_from_spec(RB); RB.loader.exec_module(rb)
        folds = rb.rolling_folds(int(ep(START)), int(ep(OOS0))); led = {k: v['L'] for k, v in R.items()}
        out['walk_forward'] = rb.walk_forward(led, {k: neigh.get(k, []) for k in R}, folds, min_trades=30)
    (H / f'SEARCH-{ea}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print('PICK', pick, 'plateau', plate, 'gate', out.get('validation_gate', {}).get('passed'), 'WF', out.get('walk_forward', {}).get('verdict'), out.get('walk_forward', {}).get('blind', {}).get('p_value'), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'search': search(sys.argv[2])
