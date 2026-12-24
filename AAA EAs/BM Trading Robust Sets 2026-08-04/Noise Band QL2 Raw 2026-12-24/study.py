"""Noise Band QL2 raw (RULES.md). From AAA EAs/EA store: uv run --with numpy python study.py ea | run [names] | table"""
import importlib.util, json, shutil, statistics, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
SRC = H / 'EA/Noise Band QL2 Research EA.mq5'; EX5 = SRC.with_suffix('.ex5')
START, END = '2020-01-01', '2026-12-19'
COM = {'USTEC.exm1': 0.625, 'US500.exm1': 0.25, 'DE30.exm1': 0.623}
NQ = dict(InpClock='0', InpRefMin='540', InpFirstCheckMin='600', InpLastCheckMin='780', InpFlatMin='955', InpK='1.4', InpStopMult='1.0', InpTargetR='2.0', InpTrail='false')
SP = dict(NQ, InpLastCheckMin='810', InpTargetR='0', InpTrail='true', InpTrailStartR='1.0')
DAX = dict(NQ, InpClock='1', InpFirstCheckMin='630', InpLastCheckMin='990', InpFlatMin='1045', InpTargetR='0', InpTrail='false')
V = {'NQ_MAIN': ('USTEC.exm1', 'H1', NQ), 'SP_MAIN': ('US500.exm1', 'M30', SP), 'DAX_MAIN': ('DE30.exm1', 'M30', DAX)}
for k, (sym, tf, inp) in list(V.items()):
    for sd in (1, 2): V[k.replace('MAIN', f'RND{sd}')] = (sym, tf, dict(inp, InpRandomDirection='true', InpSeed=str(sd)))
V.update({'DAX_K095': ('DE30.exm1', 'M30', dict(DAX, InpK='0.95', InpStopMult='1.4')), 'DAX_K110': ('DE30.exm1', 'M30', dict(DAX, InpK='1.1', InpStopMult='1.4')),
          'DAX_K095_S1': ('DE30.exm1', 'M30', dict(DAX, InpK='0.95'))})   # Addendum 1
W = dict(all=(START, END), dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', END), last12m=('2025-12-19', END))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def ea():
    b = N.harness(); log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{b.TESTER / "MetaEditor64.exe"}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-300:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def run(only):
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxNB2'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'nb2.ex5')
    for k, (sym, tf, inp) in V.items():
        if (only and k not in only) or (H / 'native' / k / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period=tf, expert_dir='CalyxNB2', expert_file='nb2.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        try: b.run_case(sym, k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-{sym}-{k}-p'
        if src.exists(): shutil.move(str(src), str(H / 'native' / k))
        print('DONE', k, flush=True)


def table():
    s2 = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s2); s2.loader.exec_module(BD); BD.H = H
    out = {}
    for k, (sym, tf, _) in V.items():
        if not (H / 'native' / k).exists(): continue
        P = BD.positions(k); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); L = []
        for p, x in zip(P, v):
            if p['sl'] <= 0: continue
            x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; cl = max(e[0] for e in p['exits'])
            L.append((p['op'], cl, (p['gross'] + p['com'] + p['swap'] - COM[sym] * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
        res = {}
        for w, (a, b_) in list(W.items()) + [(str(y), (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END)) for y in range(2020, 2027)]:
            x = [q for q in L if ep(a) <= q[0] < ep(b_)]
            if not x: res[w] = dict(trades=0); continue
            r = np.array([q[2] for q in x]); eq = np.cumsum(r); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (ep(b_) - ep(a)) / 86400 / 30.4375
            res[w] = dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / mo / 21.74, 2), R=round(float(r.sum()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2),
                          win=round(float((r > 0).mean() * 100), 1), dd=round(dd, 1), overnight=int(sum((q[1] - q[0]) > 12 * 3600 for q in x)))
        out[k] = res; a = res['all']
        print(f"{k:9s} n {a['trades']} ({a['per_month']}/m {a['per_day']}/d) R {a['R']} PF {a['PF']} win {a['win']} DD {a['dd']} overnight {a['overnight']} | dev {res['dev'].get('R')} val {res['val'].get('R')} oos {res['oos'].get('R')} 12m {res['last12m'].get('R')} | " + ' '.join(f"{y}:{res[str(y)].get('R')}" for y in range(2020, 2027)))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    {'ea': lambda: ea(), 'run': lambda: run(sys.argv[2:]), 'table': lambda: table()}[sys.argv[1]]()
