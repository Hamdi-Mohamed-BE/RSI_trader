"""Owner 2026-12-07: "now do the same for the gold bots on Ava" (same as `Ava Nasdaq Topstep 2026-12-07/`: 1 contract, $50k test account, micro = MGC).
Gold bots of Best 1-Step: EMA3, 3 Way Gold (breakout only, market entries), XAU RSI VWAP, ORB VP Volume Confirmed, Asia Breakout, Gold Breakout QL (A).
Data: Ava CME continuous gold GCEc1 (100 oz) in the isolated tester copy only; history starts 2024-02-28 (shorter than Nasdaq). Native Model 1, 150 ms, $50k.
EAs = the underlying strategy EX5 sources (FULL_ITEMS expert_path; GBQL v1.21) with the Best 1-Step package inputs minus the wrapper-only keys, research copies with
the Nasdaq study's TICK_HDR (prices rounded to the tick; every opening order = 1 contract; no-change modifies skipped) plus, so a 1-contract signal is never dropped:
  GBQL: `return (v < mn ? 0.0 : v);` -> `return (v < mn ? mn : v);`   RSI VWAP: `if(!round_up && requested<minimum) return 0.0;` removed (it then rounds to the minimum).
The other four EAs already round size UP to the broker minimum.
Run from AAA EAs/EA store:  uv run python "<this>" build | run"""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
spec = importlib.util.spec_from_file_location('nas', B / 'Ava Nasdaq Topstep 2026-12-07/study.py'); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
AVA = N.AVA; SYM = 'GCEc1'
START, END = '2024-03-01', '2026-12-05'
SRC = {'ema3': B / 'AAA Final EAs/AAA Final EMA3 EA/AAA Final EMA3 EA.mq5',
       '3-way-gold': B / '3 Way Gold EA/3 Way Gold EA.mq5',
       'xau-rsi-vwap': B / 'RSI VWAP Research 2026-09-02/EA/RSI VWAP Managed EA.mq5',
       'orb-volume-profile-volume-confirmed': B / 'ORB Volume Data EA/ORB Volume Data EA.mq5',
       'asia-breakout': B / 'AAA Final EAs/AAA Final Asia Breakout EA/AAA Final Asia Breakout EA.mq5',
       'gold-breakout-ql': B / 'Gold Breakout QL Optimization 2026-12-03/EA/Gold Breakout QL v121.mq5'}
EXTRA = {'gold-breakout-ql': [('return (v < mn ? 0.0 : v);', 'return (v < mn ? mn : v);   // Ava 1-contract study: never drop a signal for size')],
         '3-way-gold': [(' if(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING){Print("3 Way Gold needs a hedging account: its three modules hold independent positions.");return INIT_FAILED;}\n',
                         ' // Ava netting study: only the breakout module is enabled (momentum / turn-of-month off), so one position at a time; hedging check removed\n')],
         'xau-rsi-vwap': [('   if(!round_up && requested<minimum) return 0.0;\n', '')]}
SHARED = {'..\\_Shared\\': B / '_Shared', '..\\..\\_Shared\\': B / '_Shared'}
EA = H / 'EA'
CASES = [('EMA3', 'ema3'), ('3WG', '3-way-gold'), ('RSIVWAP', 'xau-rsi-vwap'), ('ASIA', 'asia-breakout'), ('GBQL', 'gold-breakout-ql')]
TF = {5: 'M5', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}


def ex5(k): return EA / k / f'Ava Tick {k}.ex5'


def build():
    info = {}
    for k, src in SRC.items():
        d = EA / k; d.mkdir(parents=True, exist_ok=True)
        def local(s):
            for rel, root in SHARED.items():
                for m in set(re.findall(r'#include "' + re.escape(rel) + r'([^"]+)"', s)):
                    shutil.copy2(root / m, d / m); s = s.replace(f'#include "{rel}{m}"', f'#include "{m}"')
            return s
        for f in src.parent.glob('*.mqh'): (d / f.name).write_text(local(f.read_text(encoding='utf-8')), encoding='utf-8')
        s = local(src.read_text(encoding='utf-8'))
        for a, b in EXTRA.get(k, []): assert s.count(a) == 1, (k, a); s = s.replace(a, b)
        i = s.index('#include'); s = s[:i] + N.TICK_HDR + s[i:]
        dst = d / f'Ava Tick {k}.mq5'; dst.write_text(s, encoding='utf-8')
        log = dst.with_suffix('.compile.log'); started = time.time()
        subprocess.run(f'"{AVA / "MetaEditor64.exe"}" /portable /compile:"{dst}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
        r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith(bytes([255, 254])) else 'utf-8-sig'); assert '0 errors' in txt, (k, txt[-1500:])
        assert ex5(k).stat().st_mtime >= started - 2
        info[k] = dict(source=str(src), source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(), copy_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
                       ex5_sha256=hashlib.sha256(ex5(k).read_bytes()).hexdigest(), extra_edits=EXTRA.get(k, []), compile=txt.strip().splitlines()[-1])
        print(k, info[k]['compile'], flush=True)
    (H / 'BUILD.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def run():
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'
    pk = {e['key']: e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']}
    dest = AVA / 'MQL5/Experts/CalyxAvaGold'; dest.mkdir(parents=True, exist_ok=True)
    for name, key in CASES:
        if (b.OUT / f'nw-{SYM}-{name}-all' / 'trades.json.gz').exists(): continue
        e = pk[key]; fn = key + '.ex5'; shutil.copy2(ex5(key), dest / fn)
        inputs = {k: v for k, v in e['inputs'].items() if not k.startswith(('InpPortfolio', 'InpCalyx'))}; inputs.update(InpRiskPercent='1.0')
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'all': START.replace('-', '.')}, deposit=50_000, currency='USD', execution_delay_ms=150,
                        timeout_seconds=6 * 3600, period=TF[int(e['period'])], expert_dir='CalyxAvaGold', expert_file=fn, controls={}, common_inputs={},
                        variants={name: {'label': name, 'inputs': inputs}})
        b.run_case(SYM, name, 'all'); print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    {'build': build, 'run': run}[sys.argv[1]]()
