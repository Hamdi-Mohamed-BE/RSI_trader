"""Owner 2026-12-08 ("it should work fully automated as intended"): FTMO live, Nasdaq 5M REPLACE closed yesterday's short at 09:35 NY but never opened today's long.
Cause: after PositionClose (accepted) the code checked `if(SelectOurPosition(ticket)) return;` immediately; on a live server the closed position is still listed for a
moment, so the EA gave up, and it checks only on the 09:35 bar. The tester closes synchronously, so every backtest worked.
Fix (live only; the tester path is unchanged, so every backtest stays identical):
  * after the carry close, wait up to 5 s for the position to disappear (Sleep polling; tester = the old immediate check);
  * if the close failed, the position is still listed, or SendEntry fails, keep retrying every 5 s for InpLiveRetrySeconds (default 300 s, max 30 tries):
    close the old trade again if needed, then send today's entry (same signal bar / ATR). Stops when the EA has an entry deal today.
Stages (from AAA EAs/EA store: uv run python "<this>" <stage>): prepare | patch | compile | finish  (copied from Nasdaq 5M Carry Replace Deployment 2026-11-09/deploy.py)
Ava, clients, research copies and `Nasdaq 5M Final 2026-11-24` (a reading copy) are not touched."""
import hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; LIVE = B / '_00 Live profiles'; C14 = B / 'Current14 Plus ORB05 Portfolio 2026-10-08'
OLD = B / 'Nasdaq 5M Carry Replace Deployment 2026-11-09/EA'; NEW = H / 'EA'; NAME = 'Nasdaq 5M DI Wide ATR EA'; NEW_SRC = NEW / f'{NAME}.mq5'
EDITOR = B / '_Backtests/MT5-DMC-20260811/MetaEditor64.exe'; SHAMAP = H / 'sha-map.json'; BAK = H / 'before'
PACKAGE_DIRS = [C14 / 'Sources', LIVE / 'Packages/Best1Step/Sources/current14', LIVE / 'Packages/PropReady/package', LIVE / 'Packages/FTMO-AnyBroker/package', LIVE / 'Packages/FTMO/package',
                LIVE / 'Packages/FundedV1/package', LIVE / 'Packages/Turbo5/package', LIVE / 'Best Prop Portfolio 2026-10-20/package', LIVE / 'Best Prop 15 Portfolio 2026-10-29/package',
                LIVE / 'ftmo 1_step/package', LIVE / 'Core 9/1-Step/package', LIVE / 'Core 9/2-Step/package', LIVE / 'P4/1-Step/package', LIVE / 'P4/2-Step/package',
                LIVE / 'Best 1-Step/1-Step/package']
BUILD_SOURCES = [B / 'FTMO Thirteen EA Deployment 2026-09-27/package']   # FTMO package build copies its sources from here: patched, not compiled
MARK = 'InpLiveRetrySeconds'
OLD_BLOCK = '''      if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints)) { Print("N5EMA carry close failed: ",g_trade.ResultRetcodeDescription()); return; }
      if(SelectOurPosition(ticket)) return;
     }
   SendEntry(direction,atr,rates[1],SelectedRewardRisk(rates[1],atr));
  }'''
NEW_BLOCK = '''      bool closed=g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints);
      if(!closed) Print("N5EMA carry close failed: ",g_trade.ResultRetcodeDescription());
      if(!closed || !N5WaitFlat(5000)) { N5ArmRetry(direction,date_key,rates[1],atr); return; }   // 2026-12-08 live fix
     }
   if(!SendEntry(direction,atr,rates[1],SelectedRewardRisk(rates[1],atr))) N5ArmRetry(direction,date_key,rates[1],atr);
  }'''
HELPERS = '''// 2026-12-08 live fix (Nasdaq 5M Replace Retry Fix 2026-12-08): on a live server a just-closed position can still be listed for a moment, so REPLACE gave up
// and no entry was taken that day (FTMO 2026-12-08). Live only: wait for the close, then retry today's entry. The strategy tester path is unchanged.
input int    InpLiveRetrySeconds=300;      // live only: keep retrying today's 09:35 entry this many seconds if the close / entry did not go through (0 = off)
int g_retry_dir=0,g_retry_key=0,g_retry_count=0;
datetime g_retry_until=0,g_retry_next=0;
MqlRates g_retry_bar;
double g_retry_atr=0.0;

bool N5WaitFlat(const int milliseconds)
  {
   ulong ticket=0;
   if(MQLInfoInteger(MQL_TESTER)) return !SelectOurPosition(ticket);
   uint started=GetTickCount();
   while(SelectOurPosition(ticket))
     {
      if(GetTickCount()-started>(uint)milliseconds) return false;
      Sleep(100);
     }
   return true;
  }

void N5ArmRetry(const int direction,const int date_key,const MqlRates &bar,const double atr)
  {
   if(MQLInfoInteger(MQL_TESTER) || InpLiveRetrySeconds<=0 || direction==0) return;
   g_retry_dir=direction; g_retry_key=date_key; g_retry_bar=bar; g_retry_atr=atr; g_retry_count=0;
   g_retry_until=TimeCurrent()+InpLiveRetrySeconds; g_retry_next=TimeCurrent()+2;
   Print("N5EMA: today's entry is not done yet; retrying every 5 s for up to ",InpLiveRetrySeconds," s");
  }

void N5Retry()
  {
   if(g_retry_dir==0) return;
   datetime now=TimeCurrent();
   if(AlreadyTradedOnNewYorkDate(g_retry_key)) { g_retry_dir=0; return; }
   if(now>g_retry_until || g_retry_count>=30 || !InpEnableTrading) { Print("N5EMA: retry window over, no entry today"); g_retry_dir=0; return; }
   if(now<g_retry_next) return;
   g_retry_next=now+5; g_retry_count++;
   ulong ticket=0;
   if(SelectOurPosition(ticket))
     {
      int held=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
      if(InpCarryMode==0 || (InpCarryMode==3 && held==g_retry_dir)) { g_retry_dir=0; return; }
      if(InpCarryMode==1) return;
      g_trade.SetExpertMagicNumber((ulong)InpMagic);
      g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
      if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints)) { Print("N5EMA retry ",g_retry_count,": close failed: ",g_trade.ResultRetcodeDescription()); return; }
      if(!N5WaitFlat(5000)) return;
     }
   if(SendEntry(g_retry_dir,g_retry_atr,g_retry_bar,SelectedRewardRisk(g_retry_bar,g_retry_atr))) { Print("N5EMA: entry done on retry ",g_retry_count); g_retry_dir=0; }
  }

void ProcessNewBar()
  {
'''


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    raw = Path(p).read_bytes(); return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def sub1(text, old, new):
    assert text.count(old) == 1, (old[:90], text.count(old)); return text.replace(old, new)


def fix_patch(s):
    s = sub1(s, OLD_BLOCK, NEW_BLOCK)
    s = sub1(s, 'void ProcessNewBar()\n  {\n', HELPERS)
    return sub1(s, '   ManagePosition();\n   datetime bar_time=iTime(_Symbol,InpSignalTimeframe,0);\n',
                '   ManagePosition();\n   N5Retry();   // 2026-12-08 live fix\n   datetime bar_time=iTime(_Symbol,InpSignalTimeframe,0);\n')


def write_like(p, text, raw_old):
    crlf = b'\r\n' in raw_old; bom = raw_old.startswith(b'\xef\xbb\xbf'); out = text.replace('\n', '\r\n') if crlf else text
    Path(p).write_bytes((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))


def backup(p):
    dest = BAK / Path(p).relative_to(B)
    if not dest.exists(): dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)


def compile_ea(path):
    log = path.with_suffix('.compile.log'); started = time.time()
    subprocess.run(f'"{EDITOR}" /portable /compile:"{path}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    t = read(log); assert '0 errors, 0 warnings' in t, t[-2500:]
    ex5 = path.with_suffix('.ex5'); assert ex5.is_file() and ex5.stat().st_mtime >= started - 2, path; print('COMPILED', path.relative_to(B), flush=True)


def nasdaq_sources(folder):
    return [p for p in Path(folder).glob('*.mq*') if p.suffix in ('.mqh', '.mq5') and 'N5EMA carry close failed' in read(p)]


def includes(folder, name, seen=None):
    seen = set() if seen is None else seen
    if name in seen or not (Path(folder) / name).is_file(): return seen
    seen.add(name)
    for inc in re.findall(r'#include\s+"([^"]+)"', read(Path(folder) / name)): includes(folder, Path(inc).name if inc.startswith('../') is False else inc, seen)
    return seen


def prepare():
    NEW.mkdir(parents=True, exist_ok=True)
    for n in ('SafeRegimeFilter.mqh', 'DynamicTrailingSessionFilter.mqh'): shutil.copy2(OLD / n, NEW / n)
    raw = (OLD / f'{NAME}.mq5').read_bytes(); write_like(NEW_SRC, fix_patch(read(OLD / f'{NAME}.mq5').replace('\r\n', '\n')), raw)
    compile_ea(NEW_SRC); print('production', sha(NEW_SRC.with_suffix('.ex5'))[:12], 'old', sha(OLD / f'{NAME}.ex5')[:12])


def patch():
    for folder in PACKAGE_DIRS + BUILD_SOURCES:
        found = nasdaq_sources(folder); assert found, folder
        for p in found:
            text = read(p).replace('\r\n', '\n')
            if MARK in text: print('already', p.relative_to(B)); continue
            raw = p.read_bytes(); backup(p); write_like(p, fix_patch(text), raw); print('patched', p.relative_to(B))


def compile_all():
    m = json.loads(SHAMAP.read_text()) if SHAMAP.exists() else {}
    m.setdefault(sha(OLD / f'{NAME}.ex5'), dict(new=sha(NEW_SRC.with_suffix('.ex5')), file=str(NEW_SRC.with_suffix('.ex5'))))
    for folder in PACKAGE_DIRS:
        targets = {p.name for p in nasdaq_sources(folder)}; assert targets, folder
        for src in targets:
            old = sha(BAK / (Path(folder) / src).relative_to(B)); m[old] = dict(new=sha(Path(folder) / src), file=str(Path(folder) / src))
        for w in sorted(Path(folder).glob('*.mq5')):
            if not (includes(folder, w.name) & targets): continue
            ex5 = w.with_suffix('.ex5'); old = sha(ex5) if ex5.exists() else None
            if old and any(v.get('file') == str(ex5) for v in m.values()): print('skip (done)', w.name); continue
            if old: backup(ex5)
            compile_ea(w); m[old or ('new:' + str(ex5))] = dict(new=sha(ex5), file=str(ex5)); SHAMAP.write_text(json.dumps(m, indent=1))
    SHAMAP.write_text(json.dumps(m, indent=1)); print('compiled; map', len(m))


def finish():
    m = json.loads(SHAMAP.read_text()); files = {old: Path(v['file']) for old, v in m.items() if not old.startswith('new:')}
    roots = [LIVE, C14]; skip = ('superseded', 'before', 'INVALID', 'parity')
    n = 0
    for root in roots:
        for f in [p for p in root.rglob('*.ex5') if not any(s in str(p) for s in skip)]:
            old = sha(f)
            if old in files and f.resolve() != files[old].resolve(): backup(f); shutil.copy2(files[old], f); n += 1; print('copy', f.relative_to(B))
    print('binary copies replaced', n)
    for src_dir, exp_dir in ((C14 / 'Sources', C14 / 'Experts'), (LIVE / 'Packages/Best1Step/Sources/current14', LIVE / 'Packages/Best1Step/Experts')):
        for w in src_dir.glob('*.ex5'):
            e = exp_dir / w.name
            if e.exists() and sha(e) != sha(w): backup(e); shutil.copy2(w, e); print('Experts copy', e.relative_to(B))
    rep = {old: v['new'] for old, v in m.items() if not old.startswith('new:')}
    for root in roots:
        for f in [p for p in root.rglob('*') if p.is_file() and p.suffix in ('.json', '.md', '.txt') and not any(s in str(p) for s in skip)]:
            raw = f.read_bytes()
            try: t = raw.decode('utf-8')
            except UnicodeDecodeError: continue
            k = 0
            for old, new in rep.items():
                if old in t: k += t.count(old); t = t.replace(old, new)
            if k: backup(f); f.write_bytes(t.encode('utf-8')); print('rehashed', f.relative_to(B), k)
    inst = B / '_Auto Deploy/Install-BMTradingPortfolio.ps1'; t = inst.read_text(encoding='utf-8-sig'); old_path = 'Nasdaq 5M Carry Replace Deployment 2026-11-09\\EA\\Nasdaq 5M DI Wide ATR EA.ex5'
    if old_path in t:
        assert t.count(old_path) == 2; raw = inst.read_bytes(); backup(inst)
        write_like(inst, t.replace('\r\n', '\n').replace(old_path, 'Nasdaq 5M Replace Retry Fix 2026-12-08\\EA\\Nasdaq 5M DI Wide ATR EA.ex5'), raw); print('installer path updated')
    for d in ('Packages/PropReady', 'Packages/FTMO-AnyBroker', 'Packages/FTMO', 'Best Prop Portfolio 2026-10-20', 'Best Prop 15 Portfolio 2026-10-29', 'ftmo 1_step', 'Core 9/1-Step', 'Core 9/2-Step',
              'Packages/FundedV1', 'Packages/Turbo5', 'P4/1-Step', 'P4/2-Step', 'Best 1-Step/1-Step'):
        pj = LIVE / d / 'PACKAGE.json'
        if not pj.exists(): print('no PACKAGE.json', d); continue
        man = json.loads(pj.read_text(encoding='utf-8-sig')); bad = []
        for fn, digest in (man.get('files') or {}).items():
            p = LIVE / d / 'package' / fn
            if p.exists() and sha(p) != digest: bad.append(fn)
        for e in man.get('entries', []):
            ex = e.get('expert'); p = LIVE / d / 'package' / ex if ex else None
            if p and p.exists() and e.get('expert_sha') and sha(p) != e['expert_sha']: bad.append(ex)
        print('manifest', d, 'OK' if not bad else ('MISMATCH ' + str(bad)))
    for d in (LIVE / 'Packages/Edge10', LIVE / 'Packages/Mixed22', LIVE / 'Packages/Core9', LIVE / 'Packages/P4', LIVE / 'Packages/Best1Step', C14):
        if not (d / 'Checksums.json').exists(): continue
        ck = json.loads((d / 'Checksums.json').read_text(encoding='utf-8-sig')); bad = [k for k, v in ck.items() if (d / k).exists() and sha(d / k) != v]
        print('checksums', d.name, 'OK' if not bad else ('MISMATCH ' + str(bad[:5])))


if __name__ == '__main__':
    {'prepare': prepare, 'patch': patch, 'compile': compile_all, 'finish': finish}[sys.argv[1]]()
