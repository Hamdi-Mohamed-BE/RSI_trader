"""Best Plus 16 (owner 2026-12-26: "add this profile you name it (i will use with no guard on exness demo account)" -> "also to this profile add the usdjpy breakout EA mixed version with both NYC and daily range breakouts"). Study: Best 1-Step Nasdaq Skip 2026-12-26/addon.py (ADDON.json, SK_ADD):
current Best 1-Step 12 (Nasdaq 5M SKIP, EMA120, DI ON) PLUS NQ Box B2, Gold Breakout QL on BTCUSD weekdays only and the USDJPY Range Merged EA (NYC slot + Daily slot, full risk each; two charts as in Aggressive Top EAs) = 16 charts, every chart 0.5%.
Generated from profile_steady.py (Steady 12 = same minus Nasdaq 5M) by asserted text substitutions; all Steady logic (BTC chart, NQ B2 wrapper, FTMOOcoPairMagic2) unchanged.
USDJPY charts = Aggressive Top EAs (profile_agg.uj_inputs / EXTRA / TEXT; no guard: the exact Packages/Aggressive EX5 + SET files, copied).
Guarded: key P16, folder "_00 Live profiles/Firm Best Plus 16/1-Step". No guard: Packages/BestPlus16."""
import importlib.util, json, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


AG = load('profile_agg_for_plus16', HERE / 'profile_agg.py'); PA = AG.PA; B1 = AG.B1
read, write, sub1, sha = B1.read, B1.write, B1.sub1, B1.sha
FROM_B1 = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'ema3', 'overnight-bias-orb', 'gold-breakout-ql',
           'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout', 'donchian-scalper', 'gold-nightfollow-b', 'range-breakout-gold']   # 2026-12-29 owner: XAU RSI VWAP + US100 Selective ORB V3 removed, Gold NightFollow B added (15 charts; name kept)
# 2026-12-30 owner "update 16 profile to have all eas that made 30R+ only" (All EAs Ranked 2026-12-30/RANK.json, FTMO prices 2022-26): ORB VP Volume Confirmed (+26.7R) removed;
# + Gold Range Breakout (+75.9R), NQ Box A1 (+138.7R), Noise Band Nasdaq (+88.1R), Relative Strength (+68.0R) -> 18 charts (name kept). UK100 Monday dip +29.7R stays out.
OLD_NG = LIVE / 'Firm Profiles/before-pdh-Packages-BestPlus16'   # 2026-12-31: the earlier before-nightfollow copy is gone; same EMA3 files (copied through each rebuild)   # EMA3 is no longer in Packages/Best1Step (Range Breakout swap 2026-12-26): its exact tested files come from the previous Best Plus 16 package
UJ = ['usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
FROM_AGG = ['nq-box-a1', 'noise-band-nasdaq']; FROM_PB = ['relative-strength']   # no guard: exact Packages/Aggressive and Packages/ProfileB files
# 2026-12-31 owner "update all Best16 bats build to remove the other btc and keep this one": the BTC chart is the long-only BTC prior-day breakout (EA/BTC Prior Day Breakout.mq5,
# BTC Day Trade Search 2026-12-31 + Best Plus 16 Add BTC Breakout 2026-12-31 SWAP_LONG) instead of Gold Breakout QL on BTCUSD. 18 charts (name kept).
ROSTER = FROM_B1 + ['nq-box-b2', 'btc-prior-day-breakout'] + FROM_AGG + FROM_PB + UJ
TAG = 'P16'; VERSION = 'FIRM-BESTPLUS16-20261231-PDH18'; SCRIPT = 'Install-BestPlus16-Firms.ps1'; NG = LIVE / 'Packages/BestPlus16'
BTC_SRC = HERE / 'EA/Gold Breakout QL BTC.mq5'   # = Best 1-Step Gold Breakout source + InpWeekdaysOnly (default false = unchanged)
PDH_SRC = HERE / 'EA/BTC Prior Day Breakout.mq5'; PDH_MAGIC = '26123103'   # 2026-12-31 long-only BTC prior-day breakout (native parity 884 / 884 vs the research LONG run)
BTC_MAGIC = '26122531'; BTC_ALIASES = ['BTCUSD', 'BTCUSDT', 'BTCUSD.', 'BTC/USD', 'BITCOIN', 'BTCUSDm']


def btc_inputs():
    v = B1.gb_inputs(False); assert v['InpMagic'] == '26120301'; v['InpMagic'] = BTC_MAGIC
    v.update(InpWeekdaysOnly='true')   # owner 2026-12-25 weekend question: FTMO BTCUSD has Saturday breaks of 2-16 h -> no BTC trading Sat / Sun (both phases)
    v.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=BTC_MAGIC, FTMOStopOrdersNoChecks='true'); return v   # as the gold chart: always placed (guard checks skipped)


def pdh_text(noguard):
    t = read(PDH_SRC)
    if noguard: t = sub1(t, 'money=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0', 'money=UR_RiskBudget()')
    return t


def pdh_inputs():
    v = PA.inputs_of(pdh_text(False)); assert v['InpMagic'] == PDH_MAGIC and v['InpSide'] == '1' and v['InpLastEntryH'] == '20' and v['InpExitH'] == '23'
    v.update(InpRiskPercent='0.5', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false')
    v.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=PDH_MAGIC, FTMOStopOrdersNoChecks='false')   # real buy stop at yesterday's high, checked by the guard at placement and every tick
    return v


def guard2(g):
    a = "input long   FTMOOcoPairMagic=26120301;"
    g = sub1(g, a, a + "\ninput long   FTMOOcoPairMagic2=" + BTC_MAGIC + ";   // Best Plus 16 2026-12-26: BTC Gold Breakout pair also counts once; 0 = off")
    g = sub1(g, "      if(FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) {",
             "      if((FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic2)) {")
    # 2026-12-30 owner: "make sure pending orders are counted as 1 risk too": EVERY EA's buy + sell pending pair on a symbol counts once (larger side), keyed by symbol + magic
    # (adds the USDJPY Breakout NYC / Daily pairs; the two Gold Breakout pairs were already counted once). FTMOPendingPairOnce=false = the old rule.
    a = "input long   FTMOOcoPairMagic2=" + BTC_MAGIC + ";"
    g = sub1(g, a, "input bool   FTMOPendingPairOnce=true;   // 2026-12-30 owner: every EA's buy + sell pending pair on one symbol counts ONCE (larger side) in the open-risk caps\n" + a)
    g = sub1(g, "   string pk_s[];double pk_b[],pk_x[];", "   string pk_s[],pk_y[];double pk_b[],pk_x[];")
    g = sub1(g, "      if((FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic2)) {",
             "      if(FTMOPendingPairOnce || (FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic2)) {\n"
             "         string pkey=os+\"|\"+IntegerToString(OrderGetInteger(ORDER_MAGIC));")
    g = sub1(g, "         int j=-1;for(int q=0;q<ArraySize(pk_s);q++)if(pk_s[q]==os){j=q;break;}\n         if(j<0){j=ArraySize(pk_s);ArrayResize(pk_s,j+1);ArrayResize(pk_b,j+1);ArrayResize(pk_x,j+1);pk_s[j]=os;pk_b[j]=0;pk_x[j]=0;}",
             "         int j=-1;for(int q=0;q<ArraySize(pk_s);q++)if(pk_s[q]==pkey){j=q;break;}\n         if(j<0){j=ArraySize(pk_s);ArrayResize(pk_s,j+1);ArrayResize(pk_y,j+1);ArrayResize(pk_b,j+1);ArrayResize(pk_x,j+1);pk_s[j]=pkey;pk_y[j]=os;pk_b[j]=0;pk_x[j]=0;}")
    g = sub1(g, "   for(int q=0;q<ArraySize(pk_s);q++){double ol=MathMax(pk_b[q],pk_x[q]);total+=ol;if(pk_s[q]==symbol)same+=ol;reserve+=ol;}",
             "   for(int q=0;q<ArraySize(pk_s);q++){double ol=MathMax(pk_b[q],pk_x[q]);total+=ol;if(pk_y[q]==symbol)same+=ol;reserve+=ol;}")
    # 2026-12-30 owner "apply all 3 fixes" (FTMO 2-Step rules review; ftmo.com Trading Objectives / FAQ / Forbidden Trading Practices read 2026-12-30):
    # 1) Gold Breakout "no checks" stop orders now obey the news block (funded: no order execution +-2 min around restricted news, incl. pending orders)
    g = sub1(g, "   if(entry && !FTMOFreeStop(r) && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,\"news window on \"+r.symbol);}",
             "   if(entry && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,\"news window on \"+r.symbol);}   // 2026-12-30 fix 1: also the no-check stop orders")
    # 2) ... and no new stop order once the account is breached or the phase target is reached (closed) / met
    a2 = "   if(FTMOFreeStop(r)) {   // owner 2026-12-09: no guard checks; size = selected risk (FTMOAllocationBudget), below the broker minimum lot = the minimum lot\n"
    g = sub1(g, a2, a2 + "      if(GlobalVariableCheck(FTMOKey(\"BREACHED_\"+IntegerToString(FTMOStartUtcTime))) || GlobalVariableCheck(FTMOKey(\"TARGET_\"+IntegerToString(FTMOStartUtcTime))))return FTMOReject(result,\"stop order refused: account breached or phase target reached\");   // 2026-12-30 fix 2\n"
             "      {double fb=AccountInfoDouble(ACCOUNT_BALANCE);if(FTMOPhase==1 && fb>=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0) && (!FirmBestDayRule || ftmo1_best_day<=0.5*(fb-FTMOInitial())+0.005) && FirmDaysMet())return FTMOReject(result,\"stop order refused: phase target met\");}\n")
    # 3) close-at-target: trigger 0.1% above the target (closing costs) and resume if the closed balance still ended below the target
    a3 = "input bool   FirmCloseAtTarget=false;"
    g = sub1(g, a3, "input double FirmTargetMarginPercent=0.1;  // 2026-12-30 fix 3: close-at-target triggers at target + this % of the initial capital; resumes if the balance ends below the target\n" + a3)
    g = sub1(g, "   if(FirmCloseAtTarget && FTMOPhase==1 && equity>=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0) && FirmDaysMet()){",
             "   {string tk=FTMOKey(\"TARGET_\"+IntegerToString(FTMOStartUtcTime));if(FirmCloseAtTarget && FTMOPhase==1 && GlobalVariableCheck(tk) && PositionsTotal()==0 && balance<FTMOInitial()*(1.0+FTMO1TargetPercent/100.0)-0.005){GlobalVariableDel(tk);PrintFormat(\"Firm guard: closed at the target but the balance %.2f ended below it -> trading resumes\",balance);}}   // 2026-12-30 fix 3\n"
             "   if(FirmCloseAtTarget && FTMOPhase==1 && equity>=FTMOInitial()*(1.0+(FTMO1TargetPercent+FirmTargetMarginPercent)/100.0) && FirmDaysMet()){")
    return g


def configure():
    PA.ROSTER = list(ROSTER); PA.TAG = TAG; PA.VERSION = VERSION; PA.SCRIPT = SCRIPT
    PA.EXTRA = {'nq-box-b2': PA.EXTRA['nq-box-b2'] if 'nq-box-b2' in PA.EXTRA else AG.EXTRA['nq-box-b2'],
                'btc-prior-day-breakout': dict(label='BTC Prior Day Breakout', symbol='BTCUSD', timeframe='M1', period=1, source=PDH_SRC)}
    PA.TEXT = {'nq-box-b2': AG.NQB_TEXT, 'btc-prior-day-breakout': pdh_text}
    PA.INPUTS = {'nq-box-b2': AG.NQB_INPUTS, 'btc-prior-day-breakout': pdh_inputs}
    for k in UJ + ['nq-box-a1']: PA.EXTRA[k] = AG.EXTRA[k]; PA.TEXT[k] = AG.TEXT[k]
    PA.INPUTS['nq-box-a1'] = AG.PB.nqa1_inputs   # noise-band-nasdaq / relative-strength: Best 1-Step native code (as Profiles A / B)
    PA.INPUTS['usdjpy-breakout-nyc'] = lambda: AG.uj_inputs('g7', True); PA.INPUTS['usdjpy-breakout-daily'] = lambda: AG.uj_inputs('g8', True)
    PA.ALIASES = {'BTCUSD': BTC_ALIASES}; PA.GUARD_INPUTS = set()
    B1.CC.LABELS.update({'nq-box-b2': 'Nasdaq Premarket Box', 'btc-gold-breakout': 'BTC Channel Breakout', 'nq-box-a1': 'Nasdaq Premarket Box A1', 'btc-prior-day-breakout': 'BTC Prior Day Breakout'})


def build_guarded(folder='Firm Best Plus 16'):
    configure(); PA.setup_b1(LIVE / folder); B1.WORD = 'eighteen'
    inc = B1.P4.flat_include

    def flat_include(slug, target, shim, noguard):
        if slug == 'btc-gold-breakout':
            assert shim and not noguard; return B1.C9.graph_copy(BTC_SRC, target, {}, True, B1.GS.gbql)   # the Gold Breakout guarded graph + InpWeekdaysOnly
        return inc(slug, target, shim, noguard)
    B1.P4.flat_include = flat_include
    g = B1.guard_text; B1.guard_text = lambda: guard2(g())
    anyb = json.loads(read(B1.ANY / 'PACKAGE.json')); edge = json.loads(read(B1.EDGE / 'Package.json'))
    B1.build_guarded(anyb, edge); B1.write_installers()
    p = LIVE / folder / '1-Step' / SCRIPT; s = p.read_bytes().decode('utf-8')
    a = "UK100=@('UK100'"; assert s.count(a) == 1; s = s.replace(a, "BTCUSD=@(" + ','.join("'" + x + "'" for x in BTC_ALIASES) + ");" + a); p.write_bytes(s.encode('utf-8'))
    # 2026-12-30: a 1.25% non-US100 symbol cap was built then REVERTED to 3x the trade risk (owner, after ../../Best Plus 16 New Caps 2026-12-30/NEWCAPS.json: 3x pass <= 180 d 97.0% vs 93.3%)
    pk = json.loads(read(LIVE / folder / '1-Step/PACKAGE.json')); assert [e['slug'] for e in pk['entries']] == ROSTER, [e['slug'] for e in pk['entries']]
    gb = {e['slug']: e for e in pk['entries']}
    g_ = read(LIVE / folder / '1-Step/CalyxFTMOGuard.mqh'); assert 'FTMOOcoPairMagic2=' + BTC_MAGIC in g_
    print('Built guarded Best Plus 16,', len(ROSTER), 'charts; BTC PDH / gold GB EX5', gb['btc-prior-day-breakout']['expert_sha'][:12], gb['gold-breakout-ql']['expert_sha'][:12], flush=True)


def build_noguard():
    B1.NOGUARD = NG; B1.SLUGS = list(ROSTER); b1ng = LIVE / 'Packages/Best1Step'; b1 = json.loads(read(b1ng / 'Package.json'))
    if NG.exists(): shutil.rmtree(NG)
    (NG / 'Experts').mkdir(parents=True); (NG / 'Sets').mkdir(); entries = []
    B1.cno_check(); B1.ng_risksupport()
    for e in b1['entries']:   # exact Best 1-Step no-guard files (natively parity-tested there)
        if e['key'] not in FROM_B1: continue
        shutil.copy2(b1ng / e['expert'], NG / e['expert']); shutil.copy2(b1ng / e['settings'], NG / e['settings'])
        entries.append(dict(e, copied_from='Packages/Best1Step', copied_sha256=sha(b1ng / e['expert'])))
    old = json.loads(read(OLD_NG / 'Package.json'))
    for e in old['entries']:   # EMA3: the exact files of the previous Best Plus 16 package (= the old Best 1-Step EMA3 build)
        if e['key'] in FROM_B1 and e['key'] not in {x['key'] for x in entries}:
            shutil.copy2(OLD_NG / e['expert'], NG / e['expert']); shutil.copy2(OLD_NG / e['settings'], NG / e['settings'])
            entries.append(dict(e, copied_from='previous Packages/BestPlus16 (' + old['version'] + ')', copied_sha256=sha(OLD_NG / e['expert'])))
    assert sorted(e['key'] for e in entries) == sorted(FROM_B1), [e['key'] for e in entries]
    # NQ Box B2: research wrapper exactly as the Aggressive no-guard build (profile_agg.build_noguard research())
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')
    folder = NG / 'Sources' / 'nqb2'; folder.mkdir(parents=True)
    for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
    write(folder / 'src_std_nq-box-b2.mqh', B1.cno_text(AG.NQB_TEXT(True))); name = 'Calyx BestPlus16 - nq-box-b2'
    write(folder / (name + '.mq5'), B1.cno_wrapper(flat.format(inc='src_std_nq-box-b2.mqh')))
    closure = B1.C9.expansion(folder, name + '.mq5'); assert '<Trade/Trade.mqh>' not in closure and 'CNO_Tick();UR_StrategyTick();' in closure
    B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NG / 'Experts' / (name + '.ex5'))
    v = dict(AG.NQB_INPUTS(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
             InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    B1.BL.write(NG / 'Sets/nq-box-b2.set', '\n'.join(k + '=' + str(x) for k, x in v.items()) + '\n')
    entries.append(dict(key='nq-box-b2', label='NQ Box B2', canonical='USTEC', period=1, magic=int(v['InpMagic']), hourly=False, expert='Experts/' + name + '.ex5', settings='Sets/nq-box-b2.set',
                        inputs=v, di_input=None, research_source=str(PA.NQB_SRC), research_sha256=sha(PA.NQB_SRC)))
    # BTC chart (2026-12-31): long-only BTC prior-day breakout, research wrapper exactly like NQ Box B2 (RiskSupport budget + CNO shim)
    folder = NG / 'Sources' / 'btcpdh'; folder.mkdir(parents=True)
    for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
    write(folder / 'src_std_btc-prior-day-breakout.mqh', B1.cno_text(pdh_text(True))); bname = 'Calyx BestPlus16 - btc-prior-day-breakout'
    write(folder / (bname + '.mq5'), B1.cno_wrapper(flat.format(inc='src_std_btc-prior-day-breakout.mqh')))
    B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (bname + '.mq5')); shutil.copy2(folder / (bname + '.ex5'), NG / 'Experts' / (bname + '.ex5'))
    v = {k: x for k, x in pdh_inputs().items() if not k.startswith('FTMO')}
    v.update(InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
             InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    B1.BL.write(NG / 'Sets/btc-prior-day-breakout.set', '\n'.join(k + '=' + str(x) for k, x in v.items()) + '\n')
    entries.append(dict(key='btc-prior-day-breakout', label='BTC Prior Day Breakout', canonical='BTCUSD', period=1, magic=int(PDH_MAGIC), hourly=False, expert='Experts/' + bname + '.ex5',
                        settings='Sets/btc-prior-day-breakout.set', inputs=v, di_input=None, research_source=str(PDH_SRC), research_sha256=sha(PDH_SRC)))
    for pkg, keys in (('Aggressive', UJ + FROM_AGG), ('ProfileB', FROM_PB)):   # USDJPY Range Merged NYC / Daily, NQ Box A1, Noise Band (Aggressive), Relative Strength (Profile B): exact no-guard files
        src = LIVE / 'Packages' / pkg; pj = json.loads(read(src / 'Package.json'))
        for e in pj['entries']:
            if e['key'] not in keys: continue
            shutil.copy2(src / e['expert'], NG / e['expert']); shutil.copy2(src / e['settings'], NG / e['settings'])
            entries.append(dict(e, copied_from='Packages/' + pkg, copied_sha256=sha(src / e['expert'])))
    entries.sort(key=lambda e: ROSTER.index(e['key']))
    assert [e['key'] for e in entries] == ROSTER and len({e['magic'] for e in entries}) == len(ROSTER)
    for name_ in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(b1ng / name_, NG / name_)
    B1.ng_risksupport()
    text = B1.BL.read(b1ng / 'Install-Portfolio.ps1')
    RISK025 = [('# owner 2026-12-09: the user chooses the risk (Enter = 0.5%, the tested value)', '# owner 2026-12-30: Enter = 0.25% (same as the FTMO one-click challenge; Best Plus 16 Out Of Sample 2026-12-30)', 1), ("Write-Host '  0.25 = low    0.5 = recommended (tested)    1 = high    any value above 0 and up to 10'", "Write-Host '  0.25 = recommended (default, same as the FTMO one-click)    0.5 = previous default    1 = high    any value above 0 and up to 10'", 1), ("Read-Host 'Risk % per trade [0.5]'", "Read-Host 'Risk % per trade [0.25]'", 1), ('if (-not $a) { $v=0.5 } elseif', 'if (-not $a) { $v=0.25 } elseif', 1)]
    for old, new, count in [('.Count -ne 11', '.Count -ne ' + str(len(ROSTER)), 3), ('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - BEST PLUS 16 PORTFOLIO (NO GUARD)', None),
                            ("UK100 = @('UK100'", "BTCUSD = @(" + ', '.join("'" + x + "'" for x in BTC_ALIASES) + "); UK100 = @('UK100'", 1),
                            ("@('USDJPY', 'USTEC', 'XAUUSD', 'UK100')", "@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'BTCUSD')", 1),
                            ('CalyxBest1StepSetup', 'CalyxBestPlus16Setup', None)] + [(o, n, c) for o, n, c in RISK025]:   # owner 2026-12-30: no-guard Enter = 0.25%
        found = text.count(old); assert found and (count is None or found == count), (old, found); text = text.replace(old, new)
    B1.BL.write(NG / 'Install-Portfolio.ps1', text)
    B1.BL.save(NG / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx BESTPLUS16 NOGUARD', entries=entries, orb_keys=[e for e in b1.get('orb_keys', []) if e in ROSTER],
                                         default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False, shared_daily_stop=False, adaptive_governor=False,
                                         selection='Best 1-Step Nasdaq Skip 2026-12-26 addon.py SK_ADD (in-sample): Best 1-Step 12 (Nasdaq 5M skip) + NQ Box B2 + BTC Gold Breakout weekdays + USDJPY Range Merged NYC + Daily (owner addition). Owner 2026-12-29: XAU RSI VWAP + US100 Selective ORB V3 removed, Gold NightFollow B added (Profiles Swap NightFollow 2026-12-29). Owner 2026-12-30: only EAs with >= 30R on FTMO prices 2022-26 (All EAs Ranked 2026-12-30): - ORB VP VC, + Gold Range Breakout, NQ Box A1, Noise Band, Relative Strength (18 charts).',
                                         compatibility='MT5 demo/live hedging accounts with BTCUSD; percentage of the current balance.', no_live_installation=True, sources=dict(best1step=b1['version'])))
    paths = [NG / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5')] + sorted((NG / 'Experts').glob('*.ex5')) + sorted((NG / 'Sets').glob('*.set'))
    B1.BL.save(NG / 'Checksums.json', {str(p.relative_to(NG)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard Best Plus 16,', len(entries), 'charts', flush=True)
