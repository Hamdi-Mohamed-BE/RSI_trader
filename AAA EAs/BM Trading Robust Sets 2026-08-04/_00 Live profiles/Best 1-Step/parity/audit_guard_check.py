"""CoTrader audit 2026-12-11: c1_check.py re-run on the guard with H1/H3/H4/H5/H6/H7 applied (same test-only lock bypass). Checks that the patched guard compiles and sizes as before."""
"""2026-12-11 CoTrader audit step 1 (C1) check. TEST-ONLY copies of the guarded Best 1-Step EAs (never installed): the guard's
account lock is replaced by "running in the tester" so the real guard sizing runs natively. OLD = 10000/equity (before C1), NEW = 1.0.
Inputs as the installer writes them: strategy request 1.5 x 0.5% = 0.75%, guard cap FTMORiskCapPercent 0.5, min lot <= 1.5x, floor stop off.
Native Model 1, Exness tester, 2026-10-01 -> 2026-11-28. python c1_check.py build | run | report"""
import gzip, importlib.util, json, os, re, shutil, subprocess, sys, html, datetime as dt
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PROF = H.parent; PKG = PROF / '1-Step'; B = PROF.parents[1]
OUT = H / 'audit-guard'; START, END = '2026-10-01', '2026-11-28'
SLUGS = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'xau-rsi-vwap', 'ema3', '3-way-gold', 'overnight-bias-orb']   # last = unaffected control
CASES = [('NEW', 100000), ('NEW', 10000)]   # audit re-check: the guard after H1-H7 (C1 already in)
TF = {k: k for k in ('M1', 'M5', 'M10', 'M15', 'M30', 'H1', 'H4')}
EDITOR = str(B / "_Backtests/MT5-DMC-20260811/MetaEditor64.exe")


def entries(): return {e['slug']: e for e in json.loads((PKG / 'PACKAGE.json').read_text(encoding='utf-8-sig'))['entries']}


def build():
    for var in ('NEW',):
        d = OUT / var / 'src'
        if d.exists(): shutil.rmtree(d)
        shutil.copytree(PKG / 'package', d)
        g = (d / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8')
        g2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy (c1_check.py): tester allowed, account lock removed\n   return MQLInfoInteger(MQL_TESTER) && MathIsValidNumber(FTMOReferenceBalance) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', g, count=1, flags=re.S)
        g3 = g2.replace('if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))', 'if(r.symbol!=FTMOExpectedSymbol || (!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)))')
        g3 = g3.replace('   int offset=0,ftmo_entries=0,losses=0,ftmo_days=0;datetime utc=0;double anchor=0;\n',
                        '   PrintFormat("C1TEST %s request %.2f lots risk %.2f -> guard %.2f lots risk %.2f cap %.2f",r.symbol,r.volume,unit*r.volume,volume,risk,FTMORiskCap());   // TEST-ONLY\n   int offset=0,ftmo_entries=0,losses=0,ftmo_days=0;datetime utc=0;double anchor=0;\n', 1)
        assert 'C1TEST' in g3
        assert g2 != g and g3 != g2; (d / 'CalyxFTMOGuard.mqh').write_text(g3, encoding='utf-8')
        s = (d / 'src_75fa4ea168c0.mqh').read_text(encoding='utf-8')
        if var == 'OLD':
            s2 = s.replace('   return equity>0 ? 1.0 : 0.0;   // C1 2026-12-11: size on the real account (was 10000.0/equity = always $10k)', '   return equity>0 ? 10000.0/equity : 0.0;')
            assert s2 != s; (d / 'src_75fa4ea168c0.mqh').write_text(s2, encoding='utf-8')
        for slug in SLUGS:
            p = d / f'B1O-{slug}.mq5'; log = p.with_suffix('.compile.log')
            subprocess.run(f'"{EDITOR}" /portable /compile:"{p}" /log:"{log}"', timeout=300)
            t = log.read_text(encoding='utf-16', errors='replace') if log.read_bytes()[:2] == b'\xff\xfe' else log.read_text(errors='replace')
            assert '0 errors' in t, t[-1500:]; print('COMPILED', var, slug, re.findall(r'\d+ errors?, \d+ warnings?', t)[-1], flush=True)


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = OUT / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); return b


def sets(path):
    return {k: v for k, v in (l.split('=', 1) for l in path.read_text(encoding='utf-8-sig').splitlines() if '=' in l and not l.startswith(';'))}


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; E = entries()
    start_epoch = int(dt.datetime.fromisoformat(START).replace(tzinfo=dt.timezone.utc).timestamp())
    for var, dep in CASES:
        dest = b.TESTER / 'MQL5/Experts/CalyxC1Check'; dest.mkdir(parents=True, exist_ok=True)
        for slug in SLUGS:
            e = E[slug]; name = f'c1-{var}-{dep // 1000}k-{slug}'; final = OUT / 'native' / f'nw-{name}'
            if (final / 'trades.json.gz').exists(): continue
            ex5 = f'{name}.ex5'; shutil.copy2(OUT / var / 'src' / f'B1O-{slug}.ex5', dest / ex5)
            inp = sets(PKG / 'Sets' / e['settings'])
            for k in ('InpRiskPercent', 'InpMomentumRiskPercent', 'InpContrarianRiskPercent'):
                if k in inp: inp[k] = '0.75'
            inp.update(FTMORiskCapPercent='0.5', FTMOReferenceBalance=str(dep), FTMOStartUtcTime=str(start_epoch), FTMOMinLotMaxMultiple='1.5', FTMO1FloorStop='false', FTMOPhase='1',
                       FTMOEntryRiskFactor='1.0', FTMOExpectedSymbol=e['symbol'], FTMOExpectedServer='TEST', FTMOExpectedCurrency='USD', FTMOExpectedLogin='1', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=dep, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                            timeout_seconds=7200, period=TF[e['timeframe']], expert_dir='CalyxC1Check', expert_file=ex5, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
            try: b.run_case(e['symbol'], name, 'p')
            except SystemExit as x: print('run_case exit', x)
            src = OUT / 'native' / f"nw-{e['symbol']}-{name}-p"
            if src.exists(): shutil.move(str(src), str(final))
            print('DONE', name, flush=True)


def orders(htm):
    t = html.unescape(re.sub(r'<[^>]+>', '|', htm)); rows = []
    for m in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\|+(\d+)\|+([A-Z0-9.]+)\|+(buy|sell)(?: (stop|limit))?\|+([\d.]+) / ([\d.]+)\|+([\d.]*)\|+([\d.]*)\|+([\d.]*)\|+(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\|+(filled|canceled|cancelled|expired|rejected)', t):
        rows.append(dict(time=m[1], sym=m[3], vol=float(m[7] or m[6]), price=float(m[8] or 0), sl=float(m[9] or 0), state=m[12]))
    return rows


def usd(sym, vol, price, sl):
    if sym.startswith('XAU'): return vol * 100 * abs(price - sl)
    if sym.startswith('USDJPY'): return vol * 100000 * abs(price - sl) / price
    return vol * abs(price - sl)   # USTEC: $1 per point per lot


def report():
    out = {}
    for var, dep in CASES:
        for slug in SLUGS:
            name = f'c1-{var}-{dep // 1000}k-{slug}'; j = OUT / 'native' / f'nw-{name}' / 'journal.txt.gz'
            if not j.exists(): out[name] = 'no run'; print(name, 'no run'); continue
            t = gzip.open(j).read().decode('utf-8', 'replace')
            m = [(float(a), float(b), float(c), float(d_)) for a, b, c, d_ in re.findall(r'C1TEST \S+ request ([\d.]+) lots risk ([\d.]+) -> guard ([\d.]+) lots risk ([\d.]+)', t)]
            med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
            out[name] = dict(signals=len(m), request_lots=[x[0] for x in m][:5], request_risk_median=med([x[1] for x in m]), guard_lots=[x[2] for x in m][:5],
                             guard_risk_median=med([x[3] for x in m]), guard_risk_pct=round(100 * med([x[3] for x in m]) / dep, 3) if m else None)
            print(name, out[name], flush=True)
    (H / 'AUDIT_GUARD_CHECK.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
