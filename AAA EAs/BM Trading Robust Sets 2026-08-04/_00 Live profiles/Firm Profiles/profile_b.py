"""Profile B (Three Profiles 2026-12-24, INPUTS-PB / PBNG): 6 EAs, built for every firm (owner 2026-12-24 "build profile A and B only for now").
  gold-breakout-ql       -> Best 1-Step Gold Breakout QL (Together v1.30, same edits; lane S_3WG = Together)
  relative-strength      -> Best 1-Step Relative Strength code (raw MAIN; lane CURRS)
  fomc-gold              -> FOMC Gold Presser EA 2026-12-15 (S4 port, live clock + restart-safe in the source; lane F19S = the all-8 no-guard build)
  dax-5am-box            -> DAX 5am Box Research EA (raw MAIN) + asserted live edits below
  nq-box-a1              -> NQ Box Research EA with A1 inputs + profile_a.nqb_text edits + restart-safe breakeven state
  usdjpy-breakout-daily  -> USDJPY Range Merged EA, G8 "Daily" slot only, full risk (InpEnableG7 false, InpSlotRiskFactor 1.0; lane NEWF), merged_ng.py edits
Guarded: key PBF, folder "_00 Live profiles/Firm Profile B/1-Step". No guard: Packages/ProfileB."""
import importlib.util, json, re, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


PA = load('profile_a_for_b', HERE / 'profile_a.py'); B1 = PA.B1; MG = load('merged_ng_pb', LIVE / 'Best 1-Step/merged_ng.py')
read, write, sub1, sha = B1.read, B1.write, B1.sub1, B1.sha
ROSTER = ['gold-breakout-ql', 'relative-strength', 'fomc-gold', 'dax-5am-box', 'nq-box-a1', 'usdjpy-breakout-daily', 'noise-band-nasdaq']   # 2026-12-24 owner: Noise Band added
TAG = 'PBF'; VERSION = 'FIRM-PROFILEB-20261224'; SCRIPT = 'Install-ProfileB-Firms.ps1'; NG = LIVE / 'Packages/ProfileB'
FOMC_SRC = ROOT / 'FOMC Gold Presser EA 2026-12-15/EA/FOMC Gold Presser EA.mq5'
DAX_SRC = ROOT / 'DAX 5am Box Raw 2026-12-23/EA/DAX 5am Box Research EA.mq5'
A1 = dict(InpBoxStartMin='555', InpLastSignalMin='720', InpTargetR='6', InpBreakeven='true', InpDailyTrend='true')   # NQ Box Optimization study_native.py A1
DAX_ALIASES = ['DE30', 'DE40', 'GER40', 'GER30', 'DAX40', 'DAX', 'GERMANY40', 'DE40.cash', 'GER40.cash', 'DE30.cash', 'DAX30', 'GER40Cash', 'DE40Cash']


def fomc_text(noguard):   # = the 2026-12-15 all-8 build (build.all8-captext.py)
    t = read(FOMC_SRC)
    if noguard: t = sub1(t, 'double FomcRiskMoney(){ return AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0; }', 'double FomcRiskMoney(){ return UR_RiskBudget(); }   // no guard: installer budget')
    return t


def fomc_inputs():
    v = PA.inputs_of(read(FOMC_SRC))
    assert v['InpMagic'] == '26121501' and v['InpThresholdA'] == '3.0' and v['InpMinStopA'] == '2.0' and v['InpTargetR'] == '2.0' and v['InpDecisionMinute'] == '50' and v['InpExitMinute'] == '120'
    v.update(InpRiskPercent='0.5', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v


def dax_text(noguard):
    # Asserted edits; tester path unchanged: (1) live broker clock (the research EA assumed server = UTC), also for bar and position times, (2) risk = InpRiskPercent of the
    # balance (was fixed InpRiskUSD), lots rounded DOWN, broker minimum if below, (3) restart-safe one decision per Frankfurt day from the deal history (g_done is lost on a restart),
    # (4) unused InpAdaptivePortfolioControls. The D1 EMA20 uses the broker's daily bars (tested on UTC days; on a UTC+2 broker the day ends 2 h earlier).
    t = read(DAX_SRC)
    t = sub1(t, 'input double InpRiskUSD=100.0;        // money at risk to the stop\n',
             'input double InpRiskPercent=0.5;      // % of the balance at risk to the stop (research EA: fixed USD)\ninput int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock\n'
             'input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks\n')
    t = sub1(t, 'datetime Loc(datetime utc){ return utc+Offset(utc); }',
             'int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }\n'
             'datetime Loc(datetime srv){ datetime utc=srv-SrvOffSec(); return utc+Offset(utc); }   // live: server time -> UTC -> Frankfurt\n'
             'bool DaxTakenToday(int dk){ if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;\n'
             '   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;\n'
             '      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;\n'
             '      if(DayKey(Loc((datetime)HistoryDealGetInteger(d,DEAL_TIME)))==dk) return true; }\n'
             '   return false; }')
    # DayKey / MinOf are defined after Loc in the source: forward declarations
    t = sub1(t, 'datetime LastSunday(int y,int m)', 'int DayKey(datetime loc); int MinOf(datetime loc);\ndatetime LastSunday(int y,int m)')
    t = sub1(t, '   g_done=dk;                                             // one decision per day (first tick at / after 11:00 Frankfurt)\n',
             '   g_done=dk;                                             // one decision per day (first tick at / after 11:00 Frankfurt)\n'
             '   if(!(bool)MQLInfoInteger(MQL_TESTER) && DaxTakenToday(dk)) return;   // restart-safe\n')
    t = sub1(t, 'int OnInit(){ g_t.SetExpertMagicNumber(InpMagic);', 'int OnInit(){ if(InpRiskPercent<=0) return INIT_PARAMETERS_INCORRECT; g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol);')
    budget = 'UR_RiskBudget()' if noguard else 'AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0'
    t = sub1(t, 'double lots=InpRiskUSD/(dist/ts*tv); lots=MathMax(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),MathMin(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),MathRound(lots/st)*st));',
             'double lots=' + budget + '/(dist/ts*tv); lots=MathMax(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),MathMin(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),MathFloor(lots/st)*st));   // rounded DOWN, minimum lot if below')
    assert 'InpRiskUSD' not in t
    return t


def dax_inputs():
    v = PA.inputs_of(dax_text(False)); assert v['InpMagic'] == '26122301' and v['InpAtrMult'] == '7.0' and v['InpTrendFilter'] == 'true' and v['InpSkipTuesday'] == 'true' and v['InpExitMin'] == '1020'
    v.update(InpRiskPercent='0.5', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v


def nqa1_text(noguard): return PA.nqb_text(noguard, be_restart=True)


def nqa1_inputs():
    v = PA.inputs_of(nqa1_text(False)); v.update(A1); v.update(InpMagic='26122311', InpRiskPercent='0.5', InpServerUtcOffset='0', InpAdaptivePortfolioControls='false')
    assert v['InpStopMode'] == '0' and v['InpDirection'] == '0' and v['InpTrend15'] == 'false' and v['InpExitMin'] == '960'; return v


def ujd_text(noguard): return MG.text(noguard)   # merged_ng applies the guard shim itself when noguard is False


def ujd_inputs(guarded=False):
    v = MG.inputs(); v.update(InpEnableG7='false', InpEnableG8='true', InpSlotRiskFactor='1.0')   # G8 "USDJPY Breakout Daily" slot only, full risk (lane NEWF)
    if guarded: v.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=str(int(v['InpMagic']) + 1), FTMOStopOrdersNoChecks='false')   # real stops through every guard check (G8 slot magic)
    return v


EXTRA = {'fomc-gold': dict(label='FOMC Gold Presser', symbol='XAUUSD', timeframe='M1', period=1, source=FOMC_SRC, files=[FOMC_SRC.parent / 'FomcDates.mqh']),
         'dax-5am-box': dict(label='DAX 5am Box', symbol='DE30', timeframe='M15', period=15, source=DAX_SRC),
         'nq-box-a1': dict(label='NQ Box A1', symbol='USTEC', timeframe='M1', period=1, source=PA.NQB_SRC),
         'usdjpy-breakout-daily': dict(label='USDJPY Breakout Daily', symbol='USDJPY', timeframe='M1', period=1, source=MG.SRC, preshim=True)}
TEXT = {'fomc-gold': fomc_text, 'dax-5am-box': dax_text, 'nq-box-a1': nqa1_text, 'usdjpy-breakout-daily': ujd_text}
INPUTS = {'fomc-gold': fomc_inputs, 'dax-5am-box': dax_inputs, 'nq-box-a1': nqa1_inputs, 'usdjpy-breakout-daily': lambda guarded=True: ujd_inputs(guarded)}
B1.CC.LABELS.update({'fomc-gold': 'Gold FOMC Presser', 'dax-5am-box': 'DAX 5am Box', 'nq-box-a1': 'Nasdaq Premarket Box A1', 'usdjpy-breakout-daily': ''})   # merged EA writes its own slot comment


def configure():
    PA.ROSTER = list(ROSTER); PA.TAG = TAG; PA.VERSION = VERSION; PA.SCRIPT = SCRIPT
    PA.EXTRA = EXTRA; PA.TEXT = TEXT; PA.INPUTS = {k: (lambda f=f: f()) for k, f in INPUTS.items()}; PA.INPUTS['usdjpy-breakout-daily'] = lambda: ujd_inputs(True)
    PA.ALIASES = {'DE30': DAX_ALIASES}; PA.GUARD_INPUTS = set()


def build_guarded():
    configure(); PA.build_guarded('Firm Profile B')


def build_noguard():
    B1.NOGUARD = NG; B1.SLUGS = list(ROSTER)
    if NG.exists(): shutil.rmtree(NG)
    (NG / 'Experts').mkdir(parents=True); (NG / 'Sets').mkdir(); entries = []
    B1.cno_check(); B1.ng_risksupport()
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')

    def compile_wrapper(slug, family, text):
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
        name = 'Calyx ProfileB - ' + slug; write(folder / (name + '.mq5'), B1.cno_wrapper(text))
        closure = B1.C9.expansion(folder, name + '.mq5')
        assert '<Trade/Trade.mqh>' not in closure and '#include "CNO_Trade.mqh"' in closure and 'CNO_Tick();UR_StrategyTick();' in closure, slug
        assert not re.search(B1.DIRECT_SEND, closure), slug
        B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NG / 'Experts' / (name + '.ex5')); return 'Experts/' + name + '.ex5'

    ng_common = dict(InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                     InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')

    def research(slug, family, text, inputs, label, canonical, period, src, extra_files=(), **more):
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True); fname = f'src_pb_{slug}.mqh'; write(folder / fname, B1.cno_text(text))
        for f in extra_files: shutil.copy2(f, folder / Path(f).name)
        exp = compile_wrapper(slug, family, flat.format(inc=fname)); v = dict(inputs, **ng_common)
        B1.BL.write(NG / 'Sets' / f'{slug}.set', '\n'.join(k + '=' + str(x) for k, x in v.items()) + '\n')
        entries.append(dict(key=slug, label=label, canonical=canonical, period=period, magic=int(v['InpMagic']), hourly=False, expert=exp, settings=f'Sets/{slug}.set', inputs=v, di_input=None,
                            research_source=str(src), research_sha256=sha(src), **more))

    research('gold-breakout-ql', 'gbql', B1.gb_text(True), B1.gb_inputs(False), B1.GB['label'], 'XAUUSD', 30, B1.GB_SRC)
    research('relative-strength', 'rs', B1.rs_text(True), B1.rs_inputs(), B1.RS['label'], 'USTEC', 1, B1.RS_SRC)
    research('fomc-gold', 'fomc', fomc_text(True), fomc_inputs(), EXTRA['fomc-gold']['label'], 'XAUUSD', 1, FOMC_SRC, [FOMC_SRC.parent / 'FomcDates.mqh'])
    research('dax-5am-box', 'dax', dax_text(True), dax_inputs(), EXTRA['dax-5am-box']['label'], 'DE30', 15, DAX_SRC)
    research('nq-box-a1', 'nqb', nqa1_text(True), nqa1_inputs(), EXTRA['nq-box-a1']['label'], 'USTEC', 1, PA.NQB_SRC)
    ui = ujd_inputs(False); research('usdjpy-breakout-daily', 'ujd', ujd_text(True), ui, EXTRA['usdjpy-breakout-daily']['label'], 'USDJPY', 1, MG.SRC, second_magic=int(ui['InpMagic']) + 1)
    research(B1.NB.SLUG, 'noiseband', B1.NB.text(True), B1.NB.inputs(), B1.NB.INFO['label'], 'USTEC', 60, B1.NB.SRC)   # 2026-12-24 owner: added
    assert [e['key'] for e in entries] == ROSTER and len({e['magic'] for e in entries}) == len(ROSTER)
    b1ng = LIVE / 'Packages/Best1Step'
    for name in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(b1ng / name, NG / name)
    B1.ng_risksupport()
    text = B1.BL.read(b1ng / 'Install-Portfolio.ps1')
    for old, new, count in [('.Count -ne 12', f'.Count -ne {len(ROSTER)}', 3), ('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - PROFILE B PORTFOLIO (NO GUARD)', None),
                            ("UK100 = @('UK100'", "DE30 = @(" + ', '.join("'" + x + "'" for x in DAX_ALIASES) + "); UK100 = @('UK100'", 1),
                            ("@('USDJPY', 'USTEC', 'XAUUSD', 'UK100')", "@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'DE30')", 1),
                            ('CalyxBest1StepSetup', 'CalyxProfileBSetup', None)]:
        found = text.count(old); assert found and (count is None or found == count), (old, found); text = text.replace(old, new)
    B1.BL.write(NG / 'Install-Portfolio.ps1', text)
    B1.BL.save(NG / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx PROFILEB NOGUARD', entries=entries, orb_keys=[], default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False,
                                         shared_daily_stop=False, adaptive_governor=False, selection='Three Profiles 2026-12-24 profile B (in-sample search, selection-biased); owner 2026-12-24: build A and B.',
                                         compatibility='MT5 demo/live hedging accounts; percentage of the current balance.', no_live_installation=True))
    paths = [NG / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5')] + sorted((NG / 'Experts').glob('*.ex5')) + sorted((NG / 'Sets').glob('*.set'))
    B1.BL.save(NG / 'Checksums.json', {str(p.relative_to(NG)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard Profile B,', len(entries), 'EAs', flush=True)
