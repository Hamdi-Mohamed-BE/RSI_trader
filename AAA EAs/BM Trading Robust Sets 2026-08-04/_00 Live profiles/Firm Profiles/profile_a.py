"""2026-12-24 owner: "remove selective orb completely from the profiles and replace with the new noise band one now" -> noise-band-nasdaq replaces us100-selective-orb-v3 (Best 1-Step noiseband.py code).
Profile A (Three Profiles 2026-12-24, INPUTS-PA / PANG): 10 EAs, built for every firm (owner 2026-12-24 "build profile A for all firms now").
Roster = the lanes of the profile-A simulation:
  donchian-scalper, overnight-bias-orb, morning-momentum, usdjpy-gotobi, usdjpy-london-open-momentum, us100-selective-orb-v3  -> Best 1-Step code (same edits)
  uk100-monday-dip        -> Best 1-Step UK100 code (FTSE S2, since-2019 lane)
  us100-orb-new-york-m30  -> FTMO-AnyBroker wrapper (guarded) / Current14 wrapper (no guard), as in the 2026-12-15 all-8 build whose runs made the lane
  eth-30d-trend           -> NEW live EA (EA/ETH 30D Trend.mq5) = lane ELF2: raw long/flat signal + assumed 2 x D1 ATR14 stop (Best 1-Step Add ETH Trend 2026-12-23)
  nq-box-b2               -> NQ Box Research EA (NQ Box Optimization 2026-12-23) with B2 inputs + asserted live edits below
Guarded: Best 1-Step guarded builder with this roster + firm_rules.py, state key PAF, folder "_00 Live profiles/Firm Profile A/1-Step".
No guard: Packages/ProfileA (RiskSupport budget + CNO shim, the Best 1-Step no-guard installer adapted to 10 EAs + ETHUSD)."""
import importlib.util, json, re, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


B1 = load('best1step_build_pa', LIVE / 'Best 1-Step/build.py'); FR = load('firm_rules_pa', HERE / 'firm_rules.py')
read, write, sub1, sha = B1.read, B1.write, B1.sub1, B1.sha
ROSTER = ['donchian-scalper', 'overnight-bias-orb', 'morning-momentum', 'uk100-monday-dip', 'noise-band-nasdaq', 'usdjpy-gotobi', 'usdjpy-london-open-momentum',
          'us100-orb-new-york-m30', 'eth-30d-trend', 'nq-box-b2']
TAG = 'PAF'; VERSION = 'FIRM-PROFILEA-20261224'; SCRIPT = 'Install-ProfileA-Firms.ps1'; NG = LIVE / 'Packages/ProfileA'
ETH_SRC = HERE / 'EA/ETH 30D Trend.mq5'
NQB_SRC = ROOT / 'NQ Box Optimization 2026-12-23/EA/NQ Box Research EA.mq5'
NQB_B2 = dict(InpBoxStartMin='510', InpLastSignalMin='600', InpStopMode='1', InpTargetR='6', InpDirection='1', InpTrend15='true')   # study_native.py B2
EXTRA = {'eth-30d-trend': dict(label='ETH 30D Trend', symbol='ETHUSD', timeframe='H1', period=60, source=ETH_SRC),
         'nq-box-b2': dict(label='NQ Box B2', symbol='USTEC', timeframe='M1', period=1, source=NQB_SRC)}
B1.CC.LABELS.update({'eth-30d-trend': 'ETH 30D Trend', 'nq-box-b2': 'Nasdaq Premarket Box', 'us100-orb-new-york-m30': 'Nasdaq ORB New York'})
ETH_ALIASES = ['ETHUSD', 'ETHUSDT', 'ETHUSD.', 'ETH/USD', 'ETHEREUM']


def eth_text(noguard):
    t = read(ETH_SRC)
    if noguard: t = sub1(t, 'money=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0', 'money=UR_RiskBudget()')
    return t


def nqb_text(noguard, be_restart=False):
    # Asserted edits; tester path unchanged: (1) live broker clock instead of the UTC-offset input, (2) restart-safe flat rule (close only a position opened on an
    # earlier NY day; the old rule closed it after an EA restart because g_done_day is lost) + one entry per NY day from the deal history, (3) risk = InpRiskPercent of the
    # balance (was fixed InpRiskUSD; the lane is sized by the simulation), (4) the M15 SMA handles are created once, (5) unused InpAdaptivePortfolioControls.
    t = read(NQB_SRC)
    t = sub1(t, 'datetime ToNy(datetime srv){ datetime u=srv-InpServerUtcOffset*3600; return u+NyOffset(u)*3600; }\ndatetime NyToSrv(datetime ny){ datetime u=ny+5*3600; if(NyOffset(u-3600)==-4) u=ny+4*3600; return u+InpServerUtcOffset*3600; }',
             'int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffset*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffset*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }   // live: broker clock\n'
             'datetime ToNy(datetime srv){ datetime u=srv-SrvOffSec(); return u+NyOffset(u)*3600; }\ndatetime NyToSrv(datetime ny){ datetime u=ny+5*3600; if(NyOffset(u-3600)==-4) u=ny+4*3600; return u+SrvOffSec(); }')
    t = sub1(t, 'input double InpRiskUSD=100.0;\n', 'input double InpRiskPercent=0.5;   // % of the balance to the stop (research EA: fixed USD)\ninput bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks\n')
    t = sub1(t, 'if(mn>=ex || g_done_day!=(int)(nyday/86400)){ g_t.PositionClose(tk); return; }',
             'if(mn>=ex || (int)(ToNy((datetime)PositionGetInteger(POSITION_TIME))/86400)!=(int)(nyday/86400)){ g_t.PositionClose(tk); return; }   // restart-safe')
    t = sub1(t, '   if(s.day_of_week==0 || s.day_of_week==6 || Holiday(nyday) || g_done_day==(int)(nyday/86400)) return;\n',
             '   if(s.day_of_week==0 || s.day_of_week==6 || Holiday(nyday) || g_done_day==(int)(nyday/86400)) return;\n   if(TakenToday(nyday)){ g_done_day=(int)(nyday/86400); return; }   // restart-safe one entry per NY day\n')
    t = sub1(t, 'int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); return INIT_SUCCEEDED; }',
             'int g_h50=INVALID_HANDLE, g_h200=INVALID_HANDLE;\n'
             'bool TakenToday(datetime nyday){ if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;\n'
             '   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;\n'
             '      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;\n'
             '      datetime x=ToNy((datetime)HistoryDealGetInteger(d,DEAL_TIME)); if(x-x%86400==nyday) return true; }\n'
             '   return false; }\n'
             'int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); if(InpRiskPercent<=0) return INIT_PARAMETERS_INCORRECT;\n'
             '   if(InpTrend15){ g_h50=iMA(_Symbol,PERIOD_M15,50,0,MODE_SMA,PRICE_CLOSE); g_h200=iMA(_Symbol,PERIOD_M15,200,0,MODE_SMA,PRICE_CLOSE); if(g_h50==INVALID_HANDLE||g_h200==INVALID_HANDLE) return INIT_FAILED; }\n'
             '   return INIT_SUCCEEDED; }')
    t = sub1(t, 'double a50[],a200[]; int h1=iMA(_Symbol,PERIOD_M15,50,0,MODE_SMA,PRICE_CLOSE), h2=iMA(_Symbol,PERIOD_M15,200,0,MODE_SMA,PRICE_CLOSE);',
             'double a50[],a200[]; int h1=g_h50, h2=g_h200;')
    t = sub1(t, 'Fixed risk InpRiskUSD per trade (1R).', 'Risk = InpRiskPercent of the balance per trade (1R; Firm Profiles build).')
    budget = 'UR_RiskBudget()' if noguard else 'AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0'
    t = sub1(t, 'double lots=MathMax(mi,MathFloor(InpRiskUSD/(risk/ts*tv)/st)*st);', 'double lots=MathMax(mi,MathFloor(' + budget + '/(risk/ts*tv)/st)*st);')
    if be_restart:   # live only: rebuild the 1R distance after an EA restart (entry = position open price, risk = |open - SL| while the SL is still the original; SL at open = breakeven done)
        t = sub1(t, '      if(InpBreakeven && !g_be && g_risk>0)\n',
                 '      if(InpBreakeven && g_risk<=0 && !(bool)MQLInfoInteger(MQL_TESTER)){ double op=PositionGetDouble(POSITION_PRICE_OPEN), osl=PositionGetDouble(POSITION_SL); if(osl>0){ g_entry=op; g_risk=MathAbs(op-osl); g_be=(g_risk<_Point); } }   // restart-safe breakeven\n'
                 '      if(InpBreakeven && !g_be && g_risk>0)\n')
    assert 'InpRiskUSD' not in t
    return t


def inputs_of(text): return {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;/]+);', text, re.M)}


def eth_inputs():
    v = inputs_of(eth_text(False)); assert v['InpMagic'] == '26122401' and v['InpLookbackDays'] == '30' and v['InpStopAtr'] == '2.0' and v['InpAtrDays'] == '14'
    v.update(InpRiskPercent='0.5', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v


def nqb_inputs():
    v = inputs_of(nqb_text(False)); v.update(NQB_B2); assert v['InpMagic'] == '26122310' and v['InpExitMin'] == '960' and v['InpBreakeven'] == 'false' and v['InpDailyTrend'] == 'false'
    v.update(InpRiskPercent='0.5', InpServerUtcOffset='0', InpAdaptivePortfolioControls='false'); return v


GUARD_INPUTS = set()   # slugs whose INPUTS function takes guarded=True/False
ALIASES = {'ETHUSD': ETH_ALIASES}
TEXT = {'eth-30d-trend': eth_text, 'nq-box-b2': nqb_text}; INPUTS = {'eth-30d-trend': eth_inputs, 'nq-box-b2': nqb_inputs}


def setup_b1(root_folder):
    B1.HERE = root_folder; B1.TAG = TAG; B1.VERSION = VERSION; B1.SCRIPT = SCRIPT; B1.SLUGS = list(ROSTER); B1.WORD = 'ten'
    B1.ROSTER = ',\n        '.join(', '.join(f"'{x}'" for x in ROSTER[i:i + 4]) for i in range(0, len(ROSTER), 4))
    if 'us100-orb-new-york-m30' not in B1.C9.FROM_ANY: B1.C9.FROM_ANY.append('us100-orb-new-york-m30')   # this process only
    orig_inc = B1.P4.flat_include

    def flat_include(slug, target, shim, noguard):
        if slug not in TEXT: return orig_inc(slug, target, shim, noguard)
        t = TEXT[slug](noguard)
        for f in EXTRA[slug].get('files', ()): shutil.copy2(f, target / Path(f).name)
        if shim and not EXTRA[slug].get('preshim'): t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t)
        name = f'src_pa_{slug}.mqh'; write(target / name, t); return name
    B1.P4.flat_include = flat_include
    for slug, info in EXTRA.items(): B1.P4.RESEARCH[slug] = dict(info, inputs=INPUTS[slug](False) if slug in GUARD_INPUTS else INPUTS[slug]())
    orig_guard = B1.guard_text; B1.guard_text = lambda: FR.guard(orig_guard())


def build_guarded(folder='Firm Profile A'):
    setup_b1(LIVE / folder)
    anyb = json.loads(read(B1.ANY / 'PACKAGE.json')); edge = json.loads(read(B1.EDGE / 'Package.json'))
    B1.build_guarded(anyb, edge); B1.write_installers()
    p = LIVE / folder / '1-Step' / SCRIPT; s = p.read_bytes().decode('utf-8')
    a = "UK100=@('UK100'"; assert s.count(a) == 1; s = s.replace(a, ''.join(k + "=@(" + ','.join("'" + x + "'" for x in v) + ");" for k, v in ALIASES.items()) + a)
    p.write_bytes(s.encode('utf-8'))


def build_noguard():
    B1.NOGUARD = NG; B1.SLUGS = list(ROSTER)
    c9 = json.loads(read(B1.CORE9_NG / 'Package.json')); p4 = json.loads(read(B1.P4_NG / 'Package.json')); cur = json.loads(read(B1.BL.CURRENT / 'Package.json'))
    if NG.exists(): shutil.rmtree(NG)
    (NG / 'Experts').mkdir(parents=True); (NG / 'Sets').mkdir(); entries = []
    B1.cno_check(); B1.ng_risksupport(); caches = {}
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')

    def compile_wrapper(slug, family, text):   # = Best 1-Step build_noguard.compile_wrapper, own EA names
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
        name = 'Calyx ProfileA - ' + slug; write(folder / (name + '.mq5'), B1.cno_wrapper(text))
        closure = B1.C9.expansion(folder, name + '.mq5')
        assert '<Trade/Trade.mqh>' not in closure and '#include "CNO_Trade.mqh"' in closure and 'CNO_Tick();UR_StrategyTick();' in closure, slug
        assert not re.search(B1.DIRECT_SEND, closure), slug
        B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NG / 'Experts' / (name + '.ex5')); return 'Experts/' + name + '.ex5'

    ng_common = dict(InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                     InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')

    def research(slug, family, fname, text, inputs, label, canonical, period, src, extra_files=()):
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True); write(folder / fname, B1.cno_text(text))
        for f in extra_files: shutil.copy2(f, folder / Path(f).name)
        exp = compile_wrapper(slug, family, flat.format(inc=fname)); v = dict(inputs, **ng_common)
        B1.BL.write(NG / 'Sets' / f'{slug}.set', '\n'.join(k + '=' + x for k, x in v.items()) + '\n')
        entries.append(dict(key=slug, label=label, canonical=canonical, period=period, magic=int(v['InpMagic']), hourly=False, expert=exp, settings=f'Sets/{slug}.set', inputs=v, di_input=None,
                            research_source=str(src), research_sha256=sha(src)))

    # package entries (inputs / sets exactly as Best 1-Step no guard: Core 9 for Selective + USDJPY, P4 for ONB; Current14 for US100 ORB NY M30 as in the all-8 build)
    pick = [(B1.CORE9_NG, e) for e in c9['entries'] if e['key'] in ('usdjpy-london-open-momentum',)] + [(B1.P4_NG, e) for e in p4['entries'] if e['key'] == 'overnight-bias-orb'] \
        + [(B1.BL.CURRENT, e) for e in cur['entries'] if e['key'] == 'us100-orb-new-york-m30']
    assert sorted(e['key'] for _, e in pick) == sorted(['usdjpy-london-open-momentum', 'overnight-bias-orb', 'us100-orb-new-york-m30'])
    for root, e in pick:
        slug = e['key']
        if slug == 'overnight-bias-orb':
            folder = NG / 'Sources' / 'p4'; folder.mkdir(parents=True, exist_ok=True); inc = B1.P4.flat_include(slug, folder, False, True)
            write(folder / inc, B1.cno_text(read(folder / inc))); expert = compile_wrapper(slug, 'p4', flat.format(inc=inc)); source = 'P4 research source (P4/build.py flat_include)'
        else:
            src, prefix = B1.NG_SRC['current14']; folder = NG / 'Sources' / 'current14'; folder.mkdir(parents=True, exist_ok=True)
            wrapper = src / (prefix + slug + '.mq5'); body = read(wrapper)
            for inc in re.findall(r'#include\s+"([^"]+)"', body):
                if not inc.startswith('../'): B1.cno_copy(src / inc, folder, caches.setdefault('current14', {}))
            expert = compile_wrapper(slug, 'current14', body); source = str(wrapper)
        inputs = dict(e['inputs'], InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        B1.BL.write(NG / e['settings'], read(root / e['settings']).rstrip('\r\n') + '\nInpCalyxNoOpposite=false\nInpCalyxNewsBlock=false\n')
        entries.append(dict(e, expert=expert, inputs=inputs, from_package=root.name, wrapper_source=source, tested_expert=e['expert'], tested_expert_sha256=sha(root / e['expert'])))
    B1.build_uk_noguard(entries, compile_wrapper, flat)
    research('morning-momentum', 'mom', 'src_b1_morning-momentum.mqh', B1.mom_text(True), B1.mom_inputs(), B1.MOM['label'], 'USTEC', 10, B1.MOM_SRC)
    research('usdjpy-gotobi', 'gotobi', 'src_b1_usdjpy-gotobi.mqh', B1.gt_text(True), B1.gt_inputs(), B1.GT['label'], 'USDJPY', 1, B1.GT_SRC, [B1.GT_SRC.parent / 'GotobiDates.mqh'])
    research(B1.NB.SLUG, 'noiseband', 'src_b1_noise-band-nasdaq.mqh', B1.NB.text(True), B1.NB.inputs(), B1.NB.INFO['label'], 'USTEC', 60, B1.NB.SRC)   # 2026-12-24 owner: replaces Selective ORB V3
    research(B1.DC.SLUG, 'donchian', 'src_b1_donchian-scalper.mqh', B1.DC.text(True), B1.DC.inputs(), B1.DC.INFO['label'], 'XAUUSD', 1, B1.DC.SRC)
    research('eth-30d-trend', 'eth', 'src_pa_eth-30d-trend.mqh', eth_text(True), eth_inputs(), EXTRA['eth-30d-trend']['label'], 'ETHUSD', 60, ETH_SRC)
    research('nq-box-b2', 'nqb', 'src_pa_nq-box-b2.mqh', nqb_text(True), nqb_inputs(), EXTRA['nq-box-b2']['label'], 'USTEC', 1, NQB_SRC)
    entries.sort(key=lambda e: ROSTER.index(e['key']))
    assert [e['key'] for e in entries] == ROSTER and len({e['magic'] for e in entries}) == len(ROSTER)
    assert next(e for e in entries if e['key'] == 'usdjpy-london-open-momentum')['inputs']['InpRequireDIAgreement'] == 'true'
    orb = ['us100-orb-new-york-m30']   # 2026-12-24: Selective ORB V3 replaced by the Nasdaq Noise Band
    for k in orb: assert float(next(e for e in entries if e['key'] == k)['inputs']['InpRewardRisk']) == 0.5, k
    b1ng = LIVE / 'Packages/Best1Step'
    for name in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(b1ng / name, NG / name)
    B1.ng_risksupport()
    text = B1.BL.read(b1ng / 'Install-Portfolio.ps1')
    for old, new, count in [('.Count -ne 12', f'.Count -ne {len(ROSTER)}', 3), ('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - PROFILE A PORTFOLIO (NO GUARD)', None),
                            ("UK100 = @('UK100'", "ETHUSD = @(" + ', '.join("'" + x + "'" for x in ETH_ALIASES) + "); UK100 = @('UK100'", 1),
                            ("@('USDJPY', 'USTEC', 'XAUUSD', 'UK100')", "@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'ETHUSD')", 1),
                            ('CalyxBest1StepSetup', 'CalyxProfileASetup', None)]:
        found = text.count(old); assert found and (count is None or found == count), (old, found); text = text.replace(old, new)
    B1.BL.write(NG / 'Install-Portfolio.ps1', text)
    B1.BL.save(NG / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx PROFILEA NOGUARD', entries=entries, orb_keys=orb, default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False,
                                         shared_daily_stop=False, adaptive_governor=False, selection='Three Profiles 2026-12-24 profile A (in-sample search, selection-biased); owner 2026-12-24: build for all firms.',
                                         compatibility='MT5 demo/live hedging accounts; percentage of the current balance.', no_live_installation=True,
                                         sources=dict(core9=c9['version'], p4=p4['version'], current14=cur.get('version'))))
    paths = [NG / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5')] + sorted((NG / 'Experts').glob('*.ex5')) + sorted((NG / 'Sets').glob('*.set'))
    B1.BL.save(NG / 'Checksums.json', {str(p.relative_to(NG)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard Profile A,', len(entries), 'EAs', flush=True)
