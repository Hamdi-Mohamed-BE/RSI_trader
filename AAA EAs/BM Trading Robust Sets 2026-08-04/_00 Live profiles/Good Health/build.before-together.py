"""Build the Good Health profile (owner 2026-12-09: "can you build profile with them??" -> no guard + FTMO 1-Step guard,
"let me control the risk make ask me and add it in new folder call it good health", special cases: "all").

Roster = the 31 strategies rated "good" on the Strategy Health board (EA store data/health/v1, 2026-12-09), including Sell Nasdaq 15min
(owner removed it from other profiles 2026-11-11), Noise Area (paper rules: no stop by design) and XAU Weakness (live "Invalid price" rejections).
Evidence: ../../FTMO Good Health 2026-12-09/README.md (in-sample, closed balance, no guard): FTMO 1-Step 0.25% first try 93.6%, median 43 d.

  * No guard/   -> Install-Portfolio.ps1 (BAT "Good Health - no guard.bat"): RiskSupport budget = % of the CURRENT BALANCE (asked; Enter 0.25),
                   Calyx No Opposite shim, weekend flat / news guard questions, one question per EA.
  * 1-Step/     -> Install-GoodHealth-1Step.ps1 (BAT "Good Health - FTMO 1-Step guard.bat"): the Best 1-Step FTMO 1-Step guard, own state key GHO.

Machinery: ../Best 1-Step/build.py is loaded as a module and driven with this roster (its guarded build, installer generator and the
research-EA edits are reused unchanged). New wrappers in this build (no earlier guarded / no-guard build existed):
  BTC POC Fibonacci, BTC Top Down FVG Liquidity, XAU Weakness, Sell Nasdaq 15min, ORB Volume Profile, XAU Elliott Wave, XAU Regime Switch
  (production sources + Full EA presets = the website / health evidence inputs), DMC Fresh Reaction XAU (Fresh Reaction wrapper + catalog preset 21,
  as Best Prop 15), Noise Band WIDE and Noise Area (research sources, asserted edits below).
Asserted edits: Noise Area gets a protective stop at the opposite noise-band edge and is sized to the risk budget (capped at the paper 1x notional),
the same assumption as Best 1-Step Add Noise Area 2026-12-05 (7/1,511 stops hit); live broker clock (tester path unchanged). Guarded XAU Weakness
places its real stop orders through the guard's stop-order path WITH every check (FTMOStopOrdersNoChecks=false, untested live). Guarded Sell Nasdaq
holds its stop in the EA and sells at market (Core 9 virtual stop).
Offline: MetaEditor compile only, no MT5 terminal.

python build.py            full build (no guard + guarded + installers)
python build.py installer  regenerate the installers only
"""
import hashlib, importlib.util, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


B1 = load('best1step_build', LIVE / 'Best 1-Step/build.py'); C9 = B1.C9; P4 = B1.P4; BL = B1.BL
read, write, sub1, sha, compile_ea, set_values = B1.read, B1.write, B1.sub1, B1.sha, B1.compile_ea, B1.set_values
VERSION = 'GOODHEALTH-20261210'; TAG = 'GHO'; SCRIPT = 'Install-GoodHealth-1Step.ps1'; WORD = 'thirty-one'
NOGUARD = HERE / 'No guard'; B1NG = LIVE / 'Packages/Best1Step'; P4NG = LIVE / 'Packages/P4'
FULL = {i['label']: i for i in json.loads(read(ROOT / 'Portfolio October 2026 ATR6 2026-11-03/FULL_ITEMS.json'))}
HEALTH = Path(ROOT).parent / 'EA store/data/health/v1/board.json'
DEFAULT_RISK = '0.25'   # FTMO Good Health 2026-12-09: 0.25% = the only risk with >= 90% first try for all 31 (installer asks)

# Strategy Health slug -> builder key (gold-breakout-ql-a is the Best 1-Step "gold-breakout-ql")
GOOD = ['asia-breakout', 'btc-poc-fibonacci', 'btc-top-down-fvg-liquidity', 'dmc-current-xau', 'dmc-fresh-reaction-us100', 'dmc-fresh-reaction-xau', 'ema3',
        'gold-band-wave', 'gold-breakout-ql', 'gold-overnight-value-area', 'morning-momentum', 'nasdaq-5m-candle-momentum', 'nasdaq-efficiency-breakout',
        'nasdaq-overnight', 'noise-area-paper', 'noise-band-wide', 'orb-volume-profile', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb',
        'relative-strength', 'sell-nasdaq-15min', 'uk100-monday-dip', 'us100-h1-orb-13utc', 'us100-month-end-flow', 'us100-orb-new-york-m30',
        'xau-elliott-wave-1-2-3', 'xau-orb-london-ny-overlap-m30', 'xau-orb-new-york-m30', 'xau-regime-switch', 'xau-rsi-vwap', 'xau-weakness']
assert len(GOOD) == 31 == len(set(GOOD))
# guarded: the 12 FTMO-AnyBroker wrappers (+ DMC Fresh XAU on the Fresh Reaction wrapper)
FROM_ANY = ['xau-rsi-vwap', 'gold-overnight-value-area', 'dmc-fresh-reaction-us100', 'ema3', 'xau-orb-london-ny-overlap-m30', 'nasdaq-overnight',
            'us100-h1-orb-13utc', 'us100-month-end-flow', 'dmc-current-xau', 'nasdaq-5m-candle-momentum', 'us100-orb-new-york-m30', 'xau-orb-new-york-m30',
            'dmc-fresh-reaction-xau']
# production / research sources through Core 9's generic guarded graph (label, symbol, timeframe, FULL_ITEMS label or None)
FULLSET = {'orb-volume-profile-volume-confirmed': ('ORB Volume Profile Volume Confirmed', 'XAUUSD', 'M5'),
           'orb-volume-profile': ('ORB Volume Profile', 'XAUUSD', 'M5'), 'xau-elliott-wave-1-2-3': ('XAU Elliott Wave 1-2-3', 'XAUUSD', 'H4'),
           'xau-regime-switch': ('XAU Regime Switch', 'XAUUSD', 'M5'), 'btc-poc-fibonacci': ('BTC POC Fibonacci', 'BTCUSD', 'M15'),
           'btc-top-down-fvg-liquidity': ('BTC Top Down FVG Liquidity', 'BTCUSD', 'M15'), 'xau-weakness': ('AAA Final XAU Weakness', 'XAUUSD', 'M30'),
           'sell-nasdaq-15min': ('Sell Nasdaq 15min', 'USTEC', 'M15')}
LABELS = {'xau-weakness': 'XAU Weakness'}
FULL_LABEL = {'xau-rsi-vwap': 'XAU RSI VWAP', 'gold-overnight-value-area': 'Gold Overnight Value Area', 'dmc-fresh-reaction-us100': 'DMC Fresh Reaction US100',
              'ema3': 'AAA Final EMA3', 'xau-orb-london-ny-overlap-m30': 'XAU ORB London NY Overlap M30', 'nasdaq-overnight': 'Nasdaq Overnight',
              'us100-h1-orb-13utc': 'US100 H1 ORB 13UTC', 'us100-month-end-flow': 'US100 Month End Flow', 'dmc-current-xau': 'DMC Current XAU',
              'us100-orb-new-york-m30': 'US100 ORB New York M30', 'xau-orb-new-york-m30': 'XAU ORB New York M30', 'dmc-fresh-reaction-xau': 'DMC Fresh Reaction XAU',
              **{k: v[0] for k, v in FULLSET.items()}}   # no guard: Full EA preset + production source (Nasdaq 5M uses the Best 1-Step REPLACE wrapper)
NB_SRC = ROOT / 'Noise Band Raw 2026-11-11/EA/Noise Band Research EA.mq5'; NA_SRC = ROOT / 'Noise Area Paper Raw 2026-12-04/EA/Noise Area Paper Research EA.mq5'
assert sha(NB_SRC).startswith('c84e51527d5ae407') and sha(NA_SRC).startswith('51637bcce6658cdb'), 'Noise sources must be the tested (Research EA Library) versions'
NOISE = {'noise-band-wide': ('Noise Band WIDE', 'USTEC', 'M30', NB_SRC), 'noise-area-paper': ('Noise Area (paper rules)', 'USTEC', 'M30', NA_SRC)}
TF = {'M1': 1, 'M5': 5, 'M10': 10, 'M15': 15, 'M30': 30, 'H1': 60, 'H4': 240}
BTC_ALIASES = ['BTCUSD', 'BTCUSDT', 'BTCUSDm', 'BTCUSD.cash', 'BTCUSD.r', 'BITCOIN', 'BTC/USD']
DMC_XAU_SET = ROOT / 'Selected Portfolio Settings 2026-09-01' / '21 DMC Fresh Reaction XAU - ASIA 3R - DYNAMIC 50-20.set'
DMC_US_SET = ROOT / 'Selected Portfolio Settings 2026-09-01' / '22 DMC Fresh Reaction US100 - NEW YORK 2R - DYNAMIC 50-20.set'
SENTINEL = '__GH_dmc-fresh-reaction-xau__.set'


# ---------------------------------------------------------------- research edits (asserted)
def noise_band_text(t, noguard):
    t = sub1(t, 'input long   InpMagic=2911120;', 'input long   InpMagic=2911120;\ninput bool   InpAdaptivePortfolioControls=false;   // Good Health build: unused, kept for the installer preset checks')
    if noguard:
        t = sub1(t, 'double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);', 'double raw=UR_RiskBudget()/MathAbs(one);   // Good Health no guard: installer budget')
    return t


def noise_area_text(t, noguard):
    t = sub1(t, 'input long   InpMagic=26120420;', 'input long   InpMagic=26120420;\n'
             'input double InpRiskPercent=0.5;          // Good Health build: risk to the protective stop (opposite band edge); guarded: the guard caps it\n'
             'input bool   InpAdaptivePortfolioControls=false;   // Good Health build: unused, kept for the installer preset checks')
    t = sub1(t, 'datetime Ny(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?4:5)*3600;}',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Good Health build: live = broker clock')
    budget = 'UR_RiskBudget()' if noguard else 'AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0'
    t = sub1(t, '''bool Open(int dir,double price){
   double one=0; if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,price,price*1.01,one)||one<=0) return false;
   double perLot=one*100.0;                                     // notional of 1 lot in account currency
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double v=MathFloor((g_mult*g_dayBal/perLot)/st+1e-9)*st; v=MathMin(v,mx);
   if(v<mn){nSmall++;return false;}
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,0,0,"NAP"):g_tr.Sell(v,_Symbol,0,0,0,"NAP");''',
             '''bool Open(int dir,double price,double stop){   // Good Health build: protective stop at the opposite band edge, sized to the risk budget, capped at the paper notional
   double one=0; if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,price,price*1.01,one)||one<=0) return false;
   double perLot=one*100.0;                                     // notional of 1 lot in account currency
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double cap=MathFloor((g_mult*g_dayBal/perLot)/st+1e-9)*st; cap=MathMin(cap,mx);
   if(cap<mn){nSmall++;return false;}
   double loss=0; if(stop<=0||!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,price,stop,loss)||loss>=0) return false;
   double v=MathFloor(((''' + budget + ''')/MathAbs(loss))/st+1e-9)*st; v=MathMax(mn,MathMin(v,cap));
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,stop,0,"NAP"):g_tr.Sell(v,_Symbol,0,stop,0,"NAP");''')
    t = sub1(t, 'if(Open(ns*g_flip,c)) g_posDay=day;', 'if(Open(ns*g_flip,c,ns*g_flip>0?lo:up)) g_posDay=day;')
    return t


def noise_text(slug, t, noguard):
    return noise_band_text(t, noguard) if slug == 'noise-band-wide' else noise_area_text(t, noguard)


def noise_inputs(slug):
    if slug == 'noise-band-wide':
        v = set_values(ROOT.parent / 'Research EA Library/Noise Band WIDE (USTEC, US500)/USTEC - WIDE tested.set')
        assert v['InpK'] == '1.4' and v['InpFlatMin'] == '955'
    else:
        v = {'InpLookbackDays': '14', 'InpTrailRef': '0', 'InpEmaPeriod': '20', 'InpSizing': '0', 'InpNotionalMult': '1.0', 'InpVolTarget': '0.02', 'InpMaxLeverage': '4.0',
             'InpVolDays': '14', 'InpRandomDirection': 'false', 'InpSeed': '1', 'InpServerUtcOffsetHours': '0', 'InpDeviationPoints': '200', 'InpMagic': '26120420'}   # PAPER = the EA defaults
    v.update(InpRiskPercent='0.5', InpAdaptivePortfolioControls='false'); return v


def full_inputs(label):
    v = {k: str(x) for k, x in FULL[label]['inputs'].items()}
    for k in ('InpRiskPercent', 'InpGridRiskPercent', 'InpMomentumRiskPercent', 'InpContrarianRiskPercent'):
        if k in v: v[k] = '0.5'
    if 'InpRiskMode' in v: v['InpRiskMode'] = '0'
    v['InpAdaptivePortfolioControls'] = 'false'; return v


def full_source(label):
    return Path(FULL[label]['expert_path']).with_suffix('.mq5')


def dmc_xau_values():   # Best Prop 15: catalog preset 21 + the keys the FTMO build added to the US100 preset
    us = next(e for e in json.loads(read(B1.ANY / 'PACKAGE.json'))['entries'] if e['slug'] == 'dmc-fresh-reaction-us100')
    ref_src = set_values(DMC_US_SET); ref_pkg = set_values(B1.ANY / 'package' / us['settings'])
    assert {k for k in ref_pkg if k in ref_src and ref_pkg[k] != ref_src[k]} == {'InpRiskPercent'}, 'unexpected FTMO conversion'
    v = set_values(DMC_XAU_SET); assert v['InpMagic'] == '1090901' and v['InpRewardRisk'] == '3.0'
    v.update({k: x for k, x in ref_pkg.items() if k not in ref_src}); v['InpRiskPercent'] = '0.5'; return v


# ---------------------------------------------------------------- guarded (FTMO 1-Step), via the Best 1-Step builder
def build_guarded():
    anyb = json.loads(read(B1.ANY / 'PACKAGE.json')); edge = json.loads(read(B1.EDGE / 'Package.json'))
    us = next(e for e in anyb['entries'] if e['slug'] == 'dmc-fresh-reaction-us100')
    anyb['entries'].append(dict(us, slug='dmc-fresh-reaction-xau', label='DMC Fresh Reaction XAU', symbol='XAUUSD', timeframe='H1', settings=SENTINEL))
    fake = []
    for slug, (label, symbol, tf) in FULLSET.items():
        real = next((e for e in edge['entries'] if e['key'] == slug), None)
        if real: fake.append(real); continue
        fake.append(dict(key=slug, canonical=symbol, production_source=str(full_source(label)), inputs=full_inputs(label), settings='FULL_ITEMS.json ' + label))
    for slug, (label, symbol, tf, src) in NOISE.items():
        fake.append(dict(key=slug, canonical=symbol, production_source=str(src), inputs=noise_inputs(slug), settings='Research EA Library tested SET'))
    edge = dict(edge, entries=fake)
    transforms = {NB_SRC.resolve(): lambda t: noise_text('noise-band-wide', t, False), NA_SRC.resolve(): lambda t: noise_text('noise-area-paper', t, False)}
    orig_gc, orig_sv = C9.graph_copy, B1.set_values

    def gc(path, target, cache, shim, transform=None):
        return orig_gc(path, target, cache, shim, transform or transforms.get(Path(path).resolve()))

    def sv(path):
        return dmc_xau_values() if Path(path).name == SENTINEL else orig_sv(path)
    C9.graph_copy = gc; B1.set_values = sv
    C9.FROM_ANY = list(FROM_ANY)
    C9.FROM_EDGE = {**{k: (LABELS.get(k, v[0]), v[1], v[2]) for k, v in FULLSET.items()}, **{k: v[:3] for k, v in NOISE.items()}}
    try:
        B1.build_guarded(anyb, edge)
    finally:
        C9.graph_copy, B1.set_values = orig_gc, orig_sv
    # XAU Weakness: real stop orders through the guard's checked stop-order path (FTMOStopOrdersNoChecks=false)
    root = HERE / '1-Step'; pkg = root / 'package'; manifest = json.loads(read(root / 'PACKAGE.json')); stem = f'{TAG}-xau-weakness'
    text = read(pkg / f'{stem}.set'); assert 'FTMOAllowStopOrders' not in text and '\nInpMagic=4080402\n' in '\n' + text
    text = text.rstrip('\n') + '\nFTMOAllowStopOrders=true\nFTMOStopOrderMagic=4080402\nFTMOStopOrdersNoChecks=false\n'
    write(pkg / f'{stem}.set', text); shutil.copy2(pkg / f'{stem}.set', root / 'Sets' / f'{stem}.set')
    for e in manifest['entries']:
        if e['slug'] == 'xau-weakness': e['settings_sha'] = sha(pkg / f'{stem}.set'); e['stop_orders'] = 'checked guard path (FTMOStopOrdersNoChecks=false)'
        if e['slug'] in NOISE or e['slug'] in FULLSET: e['label'] = LABELS.get(e['slug'], e['label'])
    relabel(manifest)
    manifest['files'] = {p.name: sha(p) for p in pkg.iterdir() if p.is_file() and p.suffix != '.log'}
    manifest.update(profile='Good Health (31 strategies rated good on the Strategy Health board, 2026-12-09)', default_risk_percent=float(DEFAULT_RISK),
                    sell_nasdaq='stop held in the EA, sold at market (Core 9 virtual stop)', xau_weakness='real stop orders through the guard with every check (untested live)',
                    noise_area='protective stop at the opposite band edge, sized to the risk (assumption, Best 1-Step Add Noise Area 2026-12-05)')
    write(root / 'PACKAGE.json', json.dumps(manifest, indent=2) + '\n')


def relabel(manifest):   # Best 1-Step labels every generic-graph entry "Edge10"; say where it really came from
    edge_keys = {e['key'] for e in json.loads(read(B1.EDGE / 'Package.json'))['entries']}
    for e in manifest['entries']:
        if e['slug'] in NOISE: e['source_package'] = 'Research EA Library source + Good Health edits (guarded graph)'
        elif e['slug'] in FULLSET and e['slug'] not in edge_keys: e['source_package'] = 'Production source + Full EA preset (Good Health guarded graph)'
        elif e['slug'] == 'dmc-fresh-reaction-xau': e['source_package'] = 'FTMO-AnyBroker Fresh Reaction wrapper + catalog preset 21 (as Best Prop 15)'


# ---------------------------------------------------------------- no guard (RiskSupport + Calyx No Opposite shim)
FLAT = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#define OnTimer UR_StrategyTimer\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n#undef OnTimer\n'
        'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
        'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')
TIMER = 'void OnTimer(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTimer();}\n'
PORTFOLIO = dict(InpPortfolioRiskMode='0', InpPortfolioPercent=DEFAULT_RISK, InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                 InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')


def ng_graph(path, folder, cache, transform=None):
    """Production include graph with the adaptive risk multiplier -> RiskSupport (as Edge 10 / Current14) and CTrade / OrderSend -> the CNO shim."""
    path = Path(path).resolve()
    if path in cache: return cache[path]
    name = 'src_gh_' + hashlib.sha256(str(path).encode()).hexdigest()[:12] + '.mqh'; cache[path] = name
    t = read(path)
    if transform: t = transform(t)
    if 'double CalyxAdaptiveRiskMultiplier(' in t:
        m = re.search(r'double\s+CalyxAdaptiveRiskMultiplier\s*\([^)]*\)\s*\{', t); i = m.end(); depth = 1
        while depth:
            depth += {'{': 1, '}': -1}.get(t[i], 0); i += 1
        t = t[:m.end()] + '\n   return UR_RiskMultiplier();\n' + t[i - 1:]
    t = B1.cno_text(t)
    t = re.sub(r'#include\s+"([^"]+)"', lambda g: g[0] if g[1] in ('CNO_Trade.mqh', 'CalyxNoOpposite.mqh') else '#include "' + ng_graph(path.parent / g[1].replace(chr(92), '/'), folder, cache) + '"', t)
    write(folder / name, t); return name


def build_noguard():
    b1 = {e['key']: e for e in json.loads(read(B1NG / 'Package.json'))['entries']}; p4 = {e['key']: e for e in json.loads(read(P4NG / 'Package.json'))['entries']}
    for pk in (B1NG, P4NG):
        for rel, digest in json.loads(read(pk / 'Checksums.json')).items(): assert sha(pk / rel) == digest, ('package altered', pk.name, rel)
    if NOGUARD.exists(): shutil.rmtree(NOGUARD)          # generated package only
    (NOGUARD / 'Experts').mkdir(parents=True); (NOGUARD / 'Sets').mkdir(); B1.cno_check(); entries = []; cache = {}
    shutil.copy2(B1NG / 'RiskSupport.mqh', NOGUARD / 'RiskSupport.mqh')   # current BALANCE budget (Best 1-Step no guard 2026-12-08)

    def compile_wrapper(slug, family, text):
        folder = NOGUARD / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
        name = 'Calyx GoodHealth - ' + slug; write(folder / (name + '.mq5'), B1.cno_wrapper(text))
        closure = C9.expansion(folder, name + '.mq5')
        assert '<Trade/Trade.mqh>' not in closure and 'CNO_Tick();UR_StrategyTick();' in closure, slug
        assert not re.search(B1.DIRECT_SEND, closure), slug
        compile_ea(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NOGUARD / 'Experts' / (name + '.ex5')); return 'Experts/' + name + '.ex5'

    def flat(inc, folder):
        body = FLAT.format(inc=inc)
        if re.search(r'void\s+OnTimer\s*\(', C9.expansion(folder, inc)): body += TIMER
        return body

    def add(slug, label, symbol, tf, expert, inputs, origin):
        inputs = dict(inputs, **{k: v for k, v in PORTFOLIO.items()}); inputs['InpRiskPercent'] = '0.5'; inputs['InpAdaptivePortfolioControls'] = 'false'
        BL.write(NOGUARD / 'Sets' / f'{slug}.set', '\n'.join(k + '=' + str(v) for k, v in inputs.items()) + '\n')
        di = 'InpRequireDIAgreement' if slug == 'nasdaq-5m-candle-momentum' else None
        entries.append(dict(key=slug, label=label, canonical=symbol, period=TF[tf], magic=int(inputs['InpMagic']), hourly=False, expert=expert, settings=f'Sets/{slug}.set',
                            inputs=inputs, di_input=di, origin=origin))

    for slug in GOOD:
        if slug in FULL_LABEL:
            label = FULL_LABEL[slug]
            folder = NOGUARD / 'Sources' / 'full'; folder.mkdir(parents=True, exist_ok=True); src = full_source(label); inc = ng_graph(src, folder, cache)
            assert 'return UR_RiskMultiplier();' in C9.expansion(folder, inc), slug
            item = FULL[label]; tf = {v: k for k, v in TF.items()}[int(item['period'])]
            add(slug, LABELS.get(slug, label), item['canonical'], tf, compile_wrapper(slug, 'full', flat(inc, folder)), full_inputs(label), dict(production_source=str(src), production_sha256=sha(src), inputs='FULL_ITEMS.json (Full EA preset)'))
        elif slug in NOISE:
            label, symbol, tf, src = NOISE[slug]; folder = NOGUARD / 'Sources' / 'noise'; folder.mkdir(parents=True, exist_ok=True)
            inc = f'src_gh_{slug}.mqh'; write(folder / inc, B1.cno_text(noise_text(slug, read(src), True)))
            add(slug, label, symbol, tf, compile_wrapper(slug, 'noise', flat(inc, folder)), noise_inputs(slug), dict(research_source=str(src), research_sha256=sha(src)))
        elif slug == 'asia-breakout':
            folder = NOGUARD / 'Sources' / 'full'; folder.mkdir(parents=True, exist_ok=True); src = B1.ASIA_SRC; inc = ng_graph(src, folder, cache)
            add(slug, 'Asia Breakout', 'XAUUSD', 'H1', compile_wrapper(slug, 'full', flat(inc, folder)), B1.asia_inputs(), dict(production_source=str(src), production_sha256=sha(src)))
        elif slug == 'nasdaq-5m-candle-momentum':   # Best 1-Step: the Current14 REPLACE + live-retry wrapper
            assert 'InpCarryMode' in read(BL.CURRENT / 'Sources/src_7d5ce7953b20.mqh')
            src, prefix = B1.NG_SRC['current14']; folder = NOGUARD / 'Sources' / 'current14'; folder.mkdir(parents=True, exist_ok=True)
            wrapper = src / (prefix + slug + '.mq5'); body = read(wrapper); c = {}
            for inc in re.findall(r'#include\s+"([^"]+)"', body):
                if not inc.startswith('../'): B1.cno_copy(src / inc, folder, c)
            e = b1[slug]; add(slug, e['label'], 'USTEC', 'M5', compile_wrapper(slug, 'current14', body), e['inputs'], dict(wrapper_source=str(wrapper)))
        elif slug in ('overnight-bias-orb', 'gold-band-wave'):
            folder = NOGUARD / 'Sources' / 'p4'; folder.mkdir(parents=True, exist_ok=True); inc = P4.flat_include(slug, folder, False, True)
            write(folder / inc, B1.cno_text(read(folder / inc))); r = P4.RESEARCH[slug]
            e = (b1 if slug in b1 else p4)[slug]; add(slug, r['label'], r['symbol'], r['timeframe'], compile_wrapper(slug, 'p4', flat(inc, folder)), e['inputs'], dict(research_source=str(r['source'])))
        elif slug == 'uk100-monday-dip':
            folder = NOGUARD / 'Sources' / 'uk'; folder.mkdir(parents=True, exist_ok=True); inc = B1.ftse_include(folder, False, True); write(folder / inc, B1.cno_text(read(folder / inc)))
            add(slug, B1.UK['label'], 'UK100', 'H1', compile_wrapper(slug, 'uk', flat(inc, folder)), dict(B1.FTSE_INPUTS), dict(research_source=str(B1.FTSE_SRC), research_sha256=sha(B1.FTSE_SRC)))
        else:   # gold-breakout-ql, morning-momentum, nasdaq-efficiency-breakout, relative-strength: Best 1-Step research edits
            fn, info, extra = {'gold-breakout-ql': (B1.gb_text, B1.GB, None), 'morning-momentum': (B1.mom_text, B1.MOM, None),
                               'nasdaq-efficiency-breakout': (B1.neb_text, B1.NEB, None), 'relative-strength': (B1.rs_text, B1.RS, None)}[slug]
            folder = NOGUARD / 'Sources' / slug; folder.mkdir(parents=True, exist_ok=True); inc = f'src_gh_{slug}.mqh'; write(folder / inc, B1.cno_text(fn(True)))
            add(slug, info['label'], info['symbol'], info['timeframe'], compile_wrapper(slug, slug, flat(inc, folder)), b1[slug]['inputs'], dict(research='Best 1-Step build.py edits'))
    assert [e['key'] for e in entries] == GOOD and len({e['magic'] for e in entries}) == 31, 'roster / magic clash'
    for name in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(B1NG / name, NOGUARD / name)
    BL.write(NOGUARD / 'Install-Portfolio.ps1', noguard_installer())
    BL.save(NOGUARD / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx GOODHEALTH NOGUARD', entries=entries, orb_keys=['us100-h1-orb-13utc', 'us100-orb-new-york-m30', 'xau-orb-new-york-m30', 'xau-orb-london-ny-overlap-m30'],
                                           default_percent=float(DEFAULT_RISK), required_margin_mode=2, news=False, ftmo_guard=False, shared_daily_stop=False, adaptive_governor=False,
                                           selection='Owner 2026-12-09: the 31 strategies rated "good" on the Strategy Health board (recent-performance screen, not a qualification); FTMO Good Health 2026-12-09 (in-sample).',
                                           compatibility='MT5 demo/live hedging accounts; risk = % of the current balance (asked). Netting and MT4 not supported.', no_live_installation=True))
    paths = [NOGUARD / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py')] + sorted((NOGUARD / 'Experts').glob('*.ex5')) + sorted((NOGUARD / 'Sets').glob('*.set'))
    BL.save(NOGUARD / 'Checksums.json', {str(p.relative_to(NOGUARD)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard,', len(entries), 'EAs', flush=True)


# ---------------------------------------------------------------- installers
def noguard_installer():
    s = read(B1NG / 'Install-Portfolio.ps1')
    for a, b, n in [('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - GOOD HEALTH PORTFOLIO (NO GUARD)', None), ('CalyxBest1StepSetup', 'CalyxGoodHealthSetup', None),
                    ("UK100 = @('UK100',", "BTCUSD = @(" + ', '.join(f"'{x}'" for x in BTC_ALIASES) + "); UK100 = @('UK100',", 1),
                    ("@('USDJPY', 'USTEC', 'XAUUSD', 'UK100')", "@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'BTCUSD')", 1),
                    ("$a=(Read-Host 'Risk % per trade [0.5]')", "$a=(Read-Host 'Risk % per trade [" + DEFAULT_RISK + "]')", 1),
                    ("if (-not $a) { $v=0.5 }", "if (-not $a) { $v=" + DEFAULT_RISK + " }", 1),
                    ("'  0.25 = low    0.5 = recommended (tested)    1 = high    any value above 0 and up to 10'",
                     "'  0.25 = recommended for 31 EAs (FTMO Good Health sim)    0.4 = higher    0.5 = high (sim: about half of FTMO 1-Step challenges fail)    any value above 0 and up to 10'", 1),
                    ('Best 1-Step was tested with Nasdaq DI OFF and USDJPY DI ON (ADX20 kept).', 'Good Health: Nasdaq 5M DI as you choose (Best 1-Step tested OFF). USDJPY is not in this profile.', 1),
                    ('.Count -ne 14', '.Count -ne 31', 3), ('A separate 14-chart profile', 'A separate 31-chart profile', 1)]:
        c = s.count(a); assert c and (n is None or c == n), (a[:60], c); s = s.replace(a, b)
    return rename(s)


def rename(s):
    s = s.replace('BEST 1-STEP', 'GOOD HEALTH')   # UI names only; study names (Best 1-Step Add ..., Search, Final ...) keep their real folder names
    return re.sub(r'Best 1-Step(?! (?:Add|Search|Final|UK100|Seven|October|FTMO Two)\b)(?!/build\.py)', 'Good Health', s)


def guarded_installer_fix():
    root = HERE / '1-Step'; p = root / SCRIPT; s = p.read_bytes().decode('utf-8').replace('\r\n', '\n')
    s = sub1(s, "USDJPY=@('USDJPY');UK100=@(", "USDJPY=@('USDJPY');BTCUSD=@(" + ','.join(f"'{x}'" for x in BTC_ALIASES) + ");UK100=@(")
    for a, b in [('Calyx-Best1Step-', 'Calyx-GoodHealth-'), ('BEST1STEP', 'GOODHEALTH'), ('.best1step-backup-', '.goodhealth-backup-')]:
        s = s.replace(a, b)
    s = rename(s)
    s = sub1(s, "{'Risk per trade, % of current equity: 0.5 / 0.75 (default) / 1.0 (max 2) [0.75]'}", "{'Risk per trade, % of current equity: 0.25 (default, 31 EAs; FTMO Good Health sim) / 0.4 / 0.5 (max 2) [" + DEFAULT_RISK + "]'}")
    s = sub1(s, "elseif($RiskMode -eq 'PERCENT'){0.75}else{500.0}", "elseif($RiskMode -eq 'PERCENT'){" + DEFAULT_RISK + "}else{500.0}")
    s = re.sub(r"(?m)^# Good Health 2026-11-18: .*$", "# Good Health 2026-12-10: the 31 strategies rated good on the Strategy Health board (2026-12-09) with the Best 1-Step FTMO 1-Step guard (state key GHO).", s, count=1)
    s = sub1(s, "thirty-one EAs / 3 Way Gold breakout only / Overnight Bias ORB + Asia Breakout + Gold Breakout QL + Morning Momentum + USDJPY Gotobi + Nasdaq Efficiency Breakout + Relative Strength / Nasdaq 5M risk factor asked",
             "thirty-one EAs rated good on the Strategy Health board (2026-12-09) / risk asked (Enter 0.25%) / Nasdaq 5M risk factor asked")
    s = sub1(s, "(FTMO 1-Step rules; default 0.5% risk,", "(FTMO 1-Step rules; default " + DEFAULT_RISK + "% risk,")
    s = sub1(s, "    if(-not $PSBoundParameters.ContainsKey('UsdJpyDIFilter')){\n        $answer=(Read-Host 'USDJPY London DI",
             "    if(-not $PSBoundParameters.ContainsKey('UsdJpyDIFilter') -and $false){   # Good Health: no USDJPY London in this profile\n        $answer=(Read-Host 'USDJPY London DI")
    p.write_bytes(s.replace('\n', '\r\n').encode('utf-8'))
    h = (root / 'Account-Helpers.ps1').read_bytes().decode('utf-8').replace('Best 1-Step requires', 'Good Health requires'); (root / 'Account-Helpers.ps1').write_bytes(h.encode('utf-8'))


def write_guarded_installer():
    B1.HERE = HERE; B1.TAG = TAG; B1.VERSION = VERSION; B1.SCRIPT = SCRIPT; B1.SLUGS = list(GOOD); B1.WORD = WORD
    B1.ROSTER = ',\n        '.join(', '.join(f"'{x}'" for x in GOOD[i:i + 4]) for i in range(0, len(GOOD), 4))
    B1.write_installers(); guarded_installer_fix()


def bats():
    names = ', '.join(LABELS.get(s, s) for s in GOOD)
    common = ('@echo off\nsetlocal\ntitle Calyx - Good Health ({t})\necho.\n'
              'echo  GOOD HEALTH - up to 31 EAs rated "good" on the Strategy Health board (2026-12-09). {d}\n'
              'echo  The installer asks the RISK PER TRADE (Enter = 0.25%%, the FTMO Good Health simulation pick for 31 EAs), then EACH EA (Enter = install).\n'
              'echo  Skip EAs without questions: -SkipEAs sell-nasdaq-15min,noise-area-paper\necho.\n')
    ng = common.format(t='no guard', d='NO GUARD: no prop limits; risk is per trade per EA and stacks across open trades. It never places orders.') + \
        'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0No guard\\Install-Portfolio.ps1" %*\n'
    g = common.format(t='FTMO 1-Step guard', d='FTMO 1-Step guard: +10%% target, 3%% daily, 10%% trailing max loss, best day at most 50%%. MT5 open, Algo Trading OFF, hedging account.') + \
        'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp01-Step\\' + SCRIPT + '" -Interactive %*\n'
    tail = 'set "CALYX_EXIT=%ERRORLEVEL%"\nif /I not "%~1"=="-ValidateOnly" pause\nexit /b %CALYX_EXIT%\n'
    (HERE / 'Good Health - no guard.bat').write_bytes((ng + tail).replace('\n', '\r\n').encode('ascii'))
    (HERE / 'Good Health - FTMO 1-Step guard.bat').write_bytes((g + tail).replace('\n', '\r\n').encode('ascii'))


def main():
    protected = [B1.ANY, B1.F1S, B1.EDGE, BL.CURRENT, B1NG, P4NG, LIVE / 'Best 1-Step/1-Step', NB_SRC.parent, NA_SRC.parent] + [full_source(l).parent for l in FULL]
    before = {str(p): sha(p) for src in protected for p in Path(src).rglob('*') if p.is_file() and p.suffix != '.log'}
    board = {r['slug']: r['status'] for r in json.loads(HEALTH.read_text(encoding='utf-8'))['strategies']}
    assert all(board[{'gold-breakout-ql': 'gold-breakout-ql-a'}.get(s, s)] == 'good' for s in GOOD), 'roster no longer all "good" on the health board'
    build_noguard(); B1.HERE = HERE; B1.TAG = TAG; B1.VERSION = VERSION; B1.SCRIPT = SCRIPT; B1.SLUGS = list(GOOD); B1.WORD = WORD
    build_guarded(); write_guarded_installer(); bats()
    after = {str(p): sha(p) for src in protected for p in Path(src).rglob('*') if p.is_file() and p.suffix != '.log'}
    assert after == before, [k for k in before if before[k] != after.get(k)][:5]
    print('DONE', VERSION, 'no MT5 terminal touched', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['installer']:
        write_guarded_installer(); BL.write(NOGUARD / 'Install-Portfolio.ps1', noguard_installer()); bats()
        ck = json.loads(read(NOGUARD / 'Checksums.json')); ck['Install-Portfolio.ps1'] = sha(NOGUARD / 'Install-Portfolio.ps1'); BL.save(NOGUARD / 'Checksums.json', ck)
    else: main()
