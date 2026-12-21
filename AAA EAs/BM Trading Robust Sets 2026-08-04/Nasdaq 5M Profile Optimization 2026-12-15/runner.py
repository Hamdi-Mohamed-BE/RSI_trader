"""Isolated native MT5 batches (adapted from EURUSD 8am Swing Low Pipeline 2026-10-21/runner.py). One MT5 optimisation per batch: InpCase 0..N-1 runs
in parallel on the local agents; each pass exports its deals + stats to Common\\Files, which are reconciled against the optimisation report.
Never touches a live terminal or a trading API."""
from pathlib import Path
from datetime import datetime, timezone
import gzip, hashlib, importlib.util, json, os, re, shutil, subprocess, time
import xml.etree.ElementTree as ET
import numpy as np, pandas as pd
import make_ea
R = Path(__file__).resolve().parent; B = R.parent
os.environ['EA_STORE_DISABLE_MT5'] = '1'
spec = importlib.util.spec_from_file_location('n5o_helpers', B / 'FTMO Exit Management Research 2026-09-27/run.py')
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h); T = h.TESTER
COMMON = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
SYMBOL = 'USTEC'; START, END = '2019-07-16', '2026-12-15'


def save(p, v): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(v, indent=1, default=str), encoding='utf-8')
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def digest(v): return hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def status(message, **kw): save(R / 'status.json', dict(message=message, utc=datetime.now(timezone.utc).isoformat(), **kw)); print(message, json.dumps(kw), flush=True)


def ledger(deals, tick_value, tick_size):
    rows = []
    if deals.empty: return rows
    for pid, d in deals.groupby('position_id', sort=False):
        d = d.sort_values(['epoch', 'ticket']); a = d[d.entry == 0]; z = d[d.entry == 1]
        assert len(a) == 1 and len(z) >= 1, 'Unsupported/incomplete native position'
        assert abs(a.volume.sum() - z.volume.sum()) < 1e-7, 'Native position not fully closed'
        f = a.iloc[0]; l = z.iloc[-1]
        net = float((d.profit + d.commission + d.swap + d.fee).sum()); unit = float(f.volume) * abs(float(f.price) - float(f.initial_sl)) * tick_value / tick_size
        assert unit > 0, 'Missing initial stop'
        rows.append(dict(op=int(f.epoch), cl=int(l.epoch), side=1 if int(f.type) == 0 else -1, volume=float(f.volume), open_price=float(f.price),
                         close_price=float((z.price * z.volume).sum() / z.volume.sum()), initial_sl=float(f.initial_sl), net=net, unit=unit, R=net / unit,
                         gross_R=float(d.profit.sum()) / unit, swap=float(d.swap.sum()), commission=float(d.commission.sum()), reason=int(l.reason)))
    rows.sort(key=lambda x: (x['cl'], x['op']))
    return rows


def xml_profits(path, count):
    ns = {'s': 'urn:schemas-microsoft-com:office:spreadsheet'}; header = None; profits = {}
    for row in ET.parse(path).getroot().findall('.//s:Row', ns):
        vals = []
        for cell in row.findall('s:Cell', ns):
            index = cell.attrib.get('{urn:schemas-microsoft-com:office:spreadsheet}Index')
            if index:
                while len(vals) < int(index) - 1: vals.append('')
            data = cell.find('s:Data', ns); vals.append(''.join(data.itertext()) if data is not None else '')
        if 'Pass' in vals and 'InpCase' in vals: header = vals; continue
        if not header or len(header) != len(vals): continue
        rec = dict(zip(header, vals))
        if rec.get('InpCase', '').lstrip('-').isdigit(): profits[int(rec['InpCase'])] = float(rec['Profit'].replace(' ', ''))
    assert sorted(profits) == list(range(count)), ('Missing optimization passes', len(profits), count)
    return profits


def batch(name, cases, model=1, start=START, end=END, optimize=True, case_value=None):
    """optimize=True: all cases as one MT5 optimisation. optimize=False: a single run with InpCase=case_value (-1 = production parity)."""
    out = R / 'native' / name; out.mkdir(parents=True, exist_ok=True)
    src = make_ea.build(cases, out)
    frozen = dict(name=name, cases=cases, start=start, end=end, model=model, optimize=optimize, case_value=case_value, symbol=SYMBOL, deposit=10000,
                  source_sha256=hashlib.sha256(src.encode()).hexdigest())
    manifest = out / 'manifest.json'
    if manifest.exists():
        assert load(manifest) == frozen, 'Frozen batch changed: ' + name
        if (out / 'results.json').exists(): return load(out / 'results.json')
    else: save(manifest, frozen)
    h.free(); source = out / 'N5Opt.mq5'; log = out / 'compile.log'; began = time.time()
    subprocess.run(f'"{T / "metaeditor64.exe"}" /portable /compile:"{source}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    body = h.text(log); assert '0 errors' in body, body[-5000:]
    binary = source.with_suffix('.ex5'); assert binary.exists() and binary.stat().st_mtime >= began - 2
    dest = T / 'MQL5/Experts/AAA Research/N5Opt20261215'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(binary, dest / 'N5Opt.ex5')
    tag = 'n5o-' + name + '-' + digest(frozen)[:8]; setname = tag + '.set'
    n = len(cases) if optimize else 1
    values = dict(InpCase=f'0||0||1||{len(cases) - 1}||Y' if optimize else case_value, InpTag=tag, **make_ea.include_inputs())
    text = '\n'.join(f'{k}={v}' for k, v in values.items()) + '\n'
    (out / 'Parameters.set').write_text(text, encoding='utf-8'); (T / 'MQL5/Profiles/Tester' / setname).write_text(text, encoding='utf-8')
    header = h.text(B / 'FTMO Exit Management Research 2026-09-27/native/gold-native/tester.ini').split('[Experts]')[0]
    ext = '.xml' if optimize else '.htm'; rp = T / 'reports/n5opt-20261215' / (tag + ext); rp.parent.mkdir(exist_ok=True)
    ini = out / 'tester.ini'; ini.write_text(header + f'''[Experts]
Enabled=0
AllowLiveTrading=0
AllowDllImport=0
[Tester]
Expert=AAA Research\\N5Opt20261215\\N5Opt
ExpertParameters={setname}
Symbol={SYMBOL}
Period=M5
Deposit=10000
Currency=USD
Leverage=1:2000
Model={model}
ExecutionMode=150
Optimization={1 if optimize else 0}
OptimizationCriterion=6
FromDate={start.replace('-', '.')}
ToDate={end.replace('-', '.')}
ForwardMode=0
Report=reports\\n5opt-20261215\\{tag + ext}
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
''', encoding='utf-8-sig')
    empty = T / 'MQL5/Profiles/Charts/Calyx Research Empty'; assert empty.is_dir() and not list(empty.glob('*.chr'))
    offsets = {p: p.stat().st_size for p in h.logfiles()}; began = time.time(); h.free()
    status('START ' + name, passes=n, model=model)
    proc = subprocess.Popen(f'"{T / "terminal64.exe"}" /portable /profile:"Calyx Research Empty" /config:"{ini}"', cwd=T, creationflags=subprocess.CREATE_NO_WINDOW)
    save(out / 'owned-process.json', dict(pid=proc.pid, started=began)); recovered = False
    try:
        while proc.poll() is None:
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                el = time.time() - began
                if el > 120 and rp.exists() and rp.stat().st_mtime >= began - 2:
                    tl = ''
                    for lf in (T / 'logs').glob('*.log'):
                        if lf.stat().st_mtime < began - 2: continue
                        with lf.open('rb') as s: s.seek(offsets.get(lf, 0)); tl += s.read().decode('utf-16-le', errors='replace')
                    if 'successfully finished' in tl and 'exit with code 0' in tl and 'crashlog generated' in tl:
                        proc.terminate(); proc.wait(timeout=30); recovered = True; break
                if el > 14 * 3600: raise subprocess.TimeoutExpired(proc.args, 14 * 3600)
    except subprocess.TimeoutExpired:
        proc.terminate(); proc.wait(timeout=30); raise RuntimeError('Owned research tester timeout; normal MT5 untouched')
    journal = ''
    for p in h.logfiles():
        if p.stat().st_mtime < began - 2: continue
        with p.open('rb') as s: s.seek(offsets.get(p, 0)); journal += s.read().decode('utf-16-le', errors='replace') + '\n'
    (out / 'journal.txt.gz').write_bytes(gzip.compress(journal.encode(), mtime=0))
    assert (proc.returncode == 0 or recovered) and rp.exists() and rp.stat().st_mtime >= began - 2, 'Missing fresh native report'
    bad = re.findall(r'.{0,80}(?:initialization failed|not enough history|access violation|array out of range|zero divide|not enough money|stop out|margin call|no disk space).{0,80}', journal, re.I)
    assert not bad, bad[:5]
    (out / ('report' + ext + '.gz')).write_bytes(gzip.compress(rp.read_bytes(), mtime=0))
    profits = xml_profits(rp, len(cases)) if optimize else {case_value: h._native_metrics(rp)['net_profit']}
    records = []
    for i in (range(len(cases)) if optimize else [case_value]):
        stem = f'{tag}-{i}'; df, sf = COMMON / (stem + '-deals.csv'), COMMON / (stem + '-stats.csv')
        assert df.exists() and sf.exists() and sf.stat().st_mtime >= began - 2, ('Missing pass export', stem)
        st = pd.read_csv(sf).iloc[0].to_dict(); trades = ledger(pd.read_csv(df), float(st['tick_value']), float(st['tick_size']))
        assert abs(sum(t['net'] for t in trades) - profits[i]) < max(.06, len(trades) * .001), ('Money reconciliation failed', i)
        assert abs(st['net'] - profits[i]) < .05 and not st['open_position'] and len(trades) == int(st['trades']), ('Stats mismatch', i)
        for suffix, p in (('deals', df), ('stats', sf)): (out / f'{i}-{suffix}.csv.gz').write_bytes(gzip.compress(p.read_bytes(), mtime=0)); p.unlink()
        records.append(dict(index=i, case=(cases[i] if i >= 0 else 'production'), native=st, trades=trades))
    save(out / 'results.json', records); status('DONE ' + name, passes=n, seconds=round(time.time() - began, 1), binary=sha(binary)[:12], recovered=recovered)
    return records
