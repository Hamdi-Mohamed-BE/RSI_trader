"""Build the Best 1-Step profile (owner 2026-11-11: "nasdaq 5m and overnight bias orb and gold band wave and EMA3 are must have ... best portfolio for 1 step ...
create guard and no guard bat files"). Evidence: ../../Best 1-Step Search 2026-11-11/ (FINAL.json, REPORT.md).

2026-11-17 roster (owner) = 9 EAs: Nasdaq 5M, USDJPY London, 3 Way Gold breakout, EMA3, US100 Selective ORB V3, XAU RSI VWAP, ORB VP Volume Confirmed,
Overnight Bias ORB, UK100 Monday dip (Sell Nasdaq removed 2026-11-11; Gold Band Wave + XAU Squeeze removed 2026-11-17). Original 2026-11-11 roster = Core 9 + P4 = 11 EAs: Nasdaq 5M (REPLACE, DI OFF default as tested), USDJPY London (DI ON as tested), 3 Way Gold breakout only, Sell Nasdaq 15min, EMA3,
ORB VP Volume Confirmed, XAU Squeeze, US100 Selective ORB V3 (0.5R), XAU RSI VWAP, Overnight Bias ORB, Gold Band Wave. This is the 'ref:Core9+P4' row of the search
(GUARD 0.5%), chosen over the rule's forced pick (11 EAs at 0.75% incl. Vault Break) because it is better on validation, OOS and MC; see REPORT.md.

  * Best 1-Step - FTMO 1-Step guard.bat -> 1-Step/  ftmo 1_step guard (10% EOD-trailing, 3% daily, best day <= 50%), own state key B1O, default risk 0.5%
  * Best 1-Step - no guard.bat          -> ../Packages/Best1Step  no guard, the already compiled Core 9 / P4 no-guard EX5s (no recompile)

Guarded wrappers: exactly the Core 9 build (../Core 9/build.py: FTMO-AnyBroker wrappers, Sell Nasdaq held stop, ORB VP VC) plus the P4 research wrappers
(../P4/build.py: Overnight Bias ORB live broker clock, Gold Band Wave restart-safe exit). Offline: MetaEditor compile only, no MT5 terminal.

python build.py            full build (compiles 11 guarded wrappers)
python build.py installer  regenerate the installer + helpers only
Run from AAA EAs/EA store:  uv run python "<this>" """
import hashlib, importlib.util, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


# 2026-12-24 owner: "update all nasdaq 5m with EMA120 +0.5R, DI ON version". Input-only: ATR trail off, stop follows the closed-bar EMA120 on M5 once open profit >= 0.5R
# (never loosened). Tested natively: Nasdaq 5M QuantLab Video 2026-12-24 (EMA120_S0.5, installed no-guard EX5). DI ON stays the installers' default question.
NAS_TRAIL = dict(InpUseATRTrailing='false', InpUseMATrailing='true', InpTrailMAPeriod='120', InpTrailMAMethod='1', InpTrailMAStartR='0.5', InpCarryMode='0')
# 2026-12-26 owner "apply skip everywhere": InpCarryMode 0 = no new trade while the previous one is still open (SKIP; was 2 REPLACE). Input only, same EX5.
# Evidence: Nasdaq 5M EMA120 1pct Since 2019 2026-12-26/SKIP.json (EA alone DI ON PF 1.26 -> 1.30), Best 1-Step Nasdaq Skip 2026-12-26/RESULTS.json + PATH2026.json (profile ~equal).


def set_override(text, over):
    lines, seen = [], set()
    for ln in text.splitlines():
        k = ln.split('=', 1)[0]
        if k in over: ln = f'{k}={over[k]}'; seen.add(k)
        lines.append(ln)
    lines += [f'{k}={v}' for k, v in over.items() if k not in seen]
    return '\n'.join(lines) + '\n'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


C9 = load('core9_build', LIVE / 'Core 9/build.py'); P4 = load('p4_build', LIVE / 'P4/build.py')
GS = load('gbql_stop', HERE / 'gbql_stop.py')   # 2026-12-09 owner: "use old version but with buy stops" (guarded Gold Breakout: real stop orders through the guard)
RP = load('risk_preview', HERE / 'risk_preview.py')   # 2026-12-09 owner: risk question + approximate risk per EA in the installers
AF = load('audit_fixes', HERE / 'audit_fixes.py')
OP = load('oco_pair', HERE / 'oco_pair.py')   # 2026-12-24 owner: Gold Breakout buy + sell stop pair counts once in the open-risk caps
FR = load('fit_rules', HERE / 'fit_rules.py')   # 2026-12-24 owner: shrink-to-fit + USTEC symbol cap 2% + best-day stop 4.9% (Guard Fit Instead Of Block 2026-12-24, NEW_US2)
# 2026-12-24 (later) owner: 'revert guard changes from today' -> active_risk.py unhooked (pending orders count again, per-symbol cap 3x)   # 2026-12-11 CoTrader audit fixes (H1-H12; owner: "do his changes as he says")
NB = load('noiseband', HERE / 'noiseband.py')   # Nasdaq Noise Band code (2026-12-24 later, owner: NOT in Best 1-Step, only in Profiles A / B; the guarded branch below is used by those rosters)
NF = load('nightfollow', HERE / 'nightfollow.py')   # 2026-12-29 owner: Gold NightFollow B replaces XAU RSI VWAP + US100 Selective ORB V3 (Profiles Swap NightFollow 2026-12-29)
RB = load('rangebreak', HERE / 'rangebreak.py')   # 2026-12-26 owner: "swap it with EMA3" - Range Breakout Gold replaces EMA3 (Best 1-Step Add Range Breakout 2026-12-26, SW_EMA3)
DC = load('donchian', HERE / 'donchian.py')   # 2026-12-21 owner: Gold Donchian Scalper replaces 3 Way Gold (Best 1-Step Add Donchian 2026-12-21, S_3WG)
CC = load('clear_comments', HERE / 'clear_comments.py')   # 2026-12-20 owner: clear order comments on every EA (presentation only)
CC.LABELS.setdefault(NF.SLUG, 'Gold NightFollow')
BL = C9.BL; read, write, sub1, sha, compile_ea, set_values = C9.read, C9.write, C9.sub1, C9.sha, CC.hook(C9.compile_ea), C9.set_values
ANY, F1S, EDGE = C9.ANY, C9.F1S, C9.EDGE; NOGUARD = LIVE / 'Packages/Best1Step'; CORE9_NG = LIVE / 'Packages/Core9'; P4_NG = LIVE / 'Packages/P4'
VERSION = 'BEST1STEP-20261229-NIGHTFOLLOW-11EA';   # 2026-12-29: XAU RSI VWAP + US100 Selective ORB V3 removed, Gold NightFollow B added (was BEST1STEP-20261226-RANGEBREAK-12EA)
TAG = 'B1O'; SCRIPT = 'Install-Best1Step-1Step.ps1'   # 2026-12-24 owner: guard back to 2.5% (risk_limits.py unhooked; 2.8% lowered the 2026 path)   # 2026-12-26: Range Breakout Gold replaces EMA3 (was BEST1STEP-20261224-EMA120-OCO-R25-FIT-12EA)
RESEARCH = ['overnight-bias-orb']   # 2026-12-08 owner: "remove uk dip from profile" (UK100 Monday dip removed; code kept below, unused while not in SLUGS)
AAA_NEW = []   # 2026-12-11 C2 (CoTrader audit): Asia Breakout REMOVED - on the documented UTC session (InpTesterServerClockMode=0) 5y -9.8% PF 0.91 (was +46.2% PF 1.33 on the 2-3 h late tester session). Was ['asia-breakout']   # 2026-11-18 owner: Asia Breakout added (Best 1-Step Add Gold 2026-11-18)
DROPPED = ['xau-squeeze-momentum-standard', 'gold-band-wave', '3-way-gold', 'ema3', 'xau-rsi-vwap', 'us100-selective-orb-v3']   # RSI VWAP + Selective V3 removed 2026-12-29 (owner)   # EMA3 removed 2026-12-26 (owner: Range Breakout swap)   # Noise Band swap reverted 2026-12-24 (owner: keep Selective ORB V3 here)   # 3 Way Gold removed 2026-12-21 (owner: Donchian swap)   # owner 2026-11-17: "keep EMA3 and RSI VWAP, remove Gold Band Wave and XAU Squeeze Momentum"
GB_NEW = ['gold-breakout-ql']   # 2026-12-03 owner: "add A to the best 1-step profile" (Best 1-Step Add Gold Breakout 2026-12-03)
MOM_NEW = ['morning-momentum']   # 2026-12-04 owner: "add morning mom EA too" (Best 1-Step Add Morning Momentum 2026-12-04)
GT_NEW = ['usdjpy-gotobi']   # 2026-12-08 owner: "add the best version to profile" + "push the new changes and apply everything" (Best 1-Step Add Gotobi 2026-12-08)
RS_NEW = []   # 2026-12-15 owner: "remove RS from profile totally" (Relative Strength removed; funded since-2019 sim: 3 y median $61.4k -> $84.7k, lost <=12 m 39.9 -> 31.1%). Was ['relative-strength']   # 2026-12-08 owner: "add relative strength to profile and pdf" (Best 1-Step Final 13 2026-12-08: F14 = F13 + RS)
NEB_NEW = ['nasdaq-efficiency-breakout']   # 2026-12-08 owner: "add this new nasdaq EA to the profile (give it a real name) ... with 5m nasdaq at the same time" (Best 1-Step Add Viewer Nasdaq 2026-12-08, NX lane)
DC_NEW = [DC.SLUG]   # 2026-12-21 owner: "yes build the Donchian swap in both versions"
RB_NEW = [RB.SLUG]   # 2026-12-26 owner: "swap it with EMA3 and build the new profiles"
NF_NEW = [NF.SLUG]   # 2026-12-29 owner: "add this new one" (Gold NightFollow B)
NB_NEW = []   # reverted 2026-12-24 (owner: "don't add the noise band here"); was: "remove selective orb completely from the profiles and replace with the new noise band one now"
SLUGS = [x for x in C9.SLUGS if x not in DROPPED] + RESEARCH + AAA_NEW + GB_NEW + MOM_NEW + GT_NEW + NEB_NEW + RS_NEW + DC_NEW + NB_NEW + RB_NEW + NF_NEW
assert len(SLUGS) == 11 and len(set(SLUGS)) == 11 and NF.SLUG in SLUGS and 'xau-rsi-vwap' not in SLUGS and 'ema3' not in SLUGS and RB.SLUG in SLUGS and 'relative-strength' not in SLUGS and 'asia-breakout' not in SLUGS and 'uk100-monday-dip' not in SLUGS and '3-way-gold' not in SLUGS and 'donchian-scalper' in SLUGS and 'us100-selective-orb-v3' not in SLUGS and NB.SLUG not in SLUGS   # 2026-11-11: Sell Nasdaq removed, UK100 Monday dip added; 2026-11-17: Gold Band Wave + XAU Squeeze removed (owner)
WORD = 'eleven'
# 2026-11-18 owner: "update the best profile to respect this and respect all the trading rules" (Best 1-Step Add Gold 2026-11-18/FINAL_PICK.json):
#   - Asia Breakout (AAA Final engine, XAUUSD H1, market entries), installer effective inputs from the Full EA portfolio (FULL_ITEMS.json);
#   - Nasdaq 5M at 0.75x the chosen risk (guarded: FTMOEntryRiskFactor on its chart only, total / symbol caps unchanged; no guard: InpPortfolioPercent / fixed USD x0.75);
#   - Calyx News Guard chart + InpCalyxNewsBlock (FTMO funded Standard 2 min, The5ers 2 min, FundingPips 5 min).
ASIA_SRC = ROOT / 'AAA Final EAs/AAA Final Asia Breakout EA/AAA Final Asia Breakout EA.mq5'
ASIA = dict(label='Asia Breakout', symbol='XAUUSD', timeframe='H1', period=60)
NEWS = LIVE / 'Calyx News Guard'
NASDAQ_FACTOR = 0.75
# 2026-12-03 Gold Breakout QL, version A (Gold Breakout QL Optimization 2026-12-03: frozen pick, native Model 4 2019-26 +94% PF 1.74, stage 6 passed except walk-forward).
# Source v1.20 = v1.10 + live broker clock (UTC hours / day), D1 trend from UTC-day bars on non-UTC brokers, InpVirtualStop (guarded: market entry at the held level,
# the guards refuse pending orders; no guard keeps the real buy stop). Native parity: Gold Breakout QL Optimization 2026-12-03/V120_PARITY.json.
GB_SRC = ROOT / 'Gold Breakout Sides 2026-12-10/EA/Gold Breakout QL v130 Together Research.mq5'   # 2026-12-10 owner: "use the Together that made 200%" (buy + sell stop together)
# was: ROOT / 'Gold Breakout QL Optimization 2026-12-03/EA/Gold Breakout QL v121.mq5'   # 2026-12-04 v1.21: keep a same-price buy stop instead of cancel + re-create every bar (V121_PARITY.json)
GB = dict(label='Gold Breakout QL', symbol='XAUUSD', timeframe='M30', period=30)
GB_PICK = dict(InpChannelBars='300', InpDirBars='288', InpStopATR='5.0', InpTargetATR='12.5', InpTrailATR='2.5', InpTrailMode='1', InpSide='0', InpD1Trend='false', InpMaxPerDay='3', InpTogether='true')   # 2026-12-10 Together

# 2026-12-04 Morning Momentum = Twin Continuation Raw 2026-12-04 MOM (InpSwing=false): M10 oscillator cross +-100, bars ending 08:40-09:30 CT, 75-pt stop, no target, out 14:50 CT.
MOM_SRC = ROOT / 'Twin Continuation Raw 2026-12-04/EA/Twin Continuation Research EA.mq5'
MOM = dict(label='Morning Momentum', symbol='USTEC', timeframe='M10', period=10)


def mom_text(noguard):
    # Asserted edits; the tester path is unchanged: (1) live broker clock instead of the fixed UTC-offset input, (2) restart-safe one trade a day (history check),
    # (3) unused InpAdaptivePortfolioControls for the installers' preset checks, (4) no guard only: the risk budget comes from RiskSupport.mqh.
    t = read(MOM_SRC)
    t = sub1(t, 'datetime Ct(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?5:6)*3600;}',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime Ct(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?5:6)*3600;}   // Best 1-Step build: live = broker clock')
    t = sub1(t, 'input int    InpServerUtcOffsetHours=0;  // Exness server = UTC\n',
             'input int    InpServerUtcOffsetHours=0;  // tester only; live uses the broker clock\ninput bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    t = sub1(t, 'void OnTick(){',
             'bool MomTakenToday(int key){   // Best 1-Step build: after an EA / terminal restart g_momDay is lost; one momentum trade per CT day\n'
             '   if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60))return true;\n'
             '   for(int i=HistoryDealsTotal()-1;i>=0;i--){ulong d=HistoryDealGetTicket(i);if(!d)continue;\n'
             '      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic+1||HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol||HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN)continue;\n'
             '      MqlDateTime x;TimeToStruct(Ct((datetime)HistoryDealGetInteger(d,DEAL_TIME)),x);if(x.year*10000+x.mon*100+x.day==key)return true;}\n'
             '   return false;}\n'
             'void OnTick(){')
    t = sub1(t, 'if(dir!=0){g_momDay=key; if(!pos&&Enter(', 'if(dir!=0){g_momDay=key; if(!pos&&!MomTakenToday(key)&&Enter(')
    if noguard: t = sub1(t, 'double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);', 'double raw=UR_RiskBudget()/MathAbs(one);   // Best 1-Step no guard: installer budget')
    return t


def mom_inputs():
    v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', mom_text(False), re.M)}
    assert v['InpMagic'] == '26120401' and v['InpMomStopPts'] == '75.0'
    v.update(InpSwing='false', InpMomentum='true', InpSizeMode='1', InpRiskPercent='0.5', InpRandomDirection='false', InpAdaptivePortfolioControls='false'); return v


# 2026-12-08 USDJPY Gotobi = USDJPY Gotobi PLB Raw 2026-12-08 MAIN (InpStrategy=1): sell at 00:55 UTC on Gotobi days (5th/10th... Tokyo fixing days, GotobiDates.mqh to 2027-12-30),
# 12-pip stop, no target, close 01:30 UTC; Dukascopy real ticks 2016-26 +168R PF 1.83, every year positive, random calendars p < 0.0001.
GT_SRC = ROOT / 'USDJPY Gotobi PLB Raw 2026-12-08/EA/USDJPY Gotobi PLB Research EA.mq5'
GT = dict(label='USDJPY Gotobi', symbol='USDJPY', timeframe='M1', period=1)


def gt_text(noguard):
    # Asserted edits; the tester path is unchanged: (1) live broker clock instead of the fixed UTC-offset input, (2) restart-safe one trade a day (history check),
    # (3) unused InpAdaptivePortfolioControls for the installers' preset checks, (4) a journal warning after the date table ends, (5) no guard only: RiskSupport budget.
    t = read(GT_SRC)
    t = sub1(t, 'datetime ToUTC(const datetime server){ return server-InpServerUTCOffsetHours*3600; }\ndatetime FromUTC(const datetime utc){ return utc+InpServerUTCOffsetHours*3600; }',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUTCOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUTCOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime ToUTC(const datetime server){ return server-SrvOffSec(); }   // Best 1-Step build: live = broker clock\ndatetime FromUTC(const datetime utc){ return utc+SrvOffSec(); }')
    t = sub1(t, 'input int    InpServerUTCOffsetHours=0;  // server clock - UTC (0 for Exness / Dukascopy custom symbol)\n',
             'input int    InpServerUTCOffsetHours=0;  // tester only; live uses the broker clock\ninput bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    t = sub1(t, '   bool gd=IsGotobi(key); if(!InpAllDays && !gd) return;\n   g_lastDay=key;\n',
             '   bool gd=IsGotobi(key); if(!InpAllDays && !gd) return;\n   if(GtTakenToday(key)){ g_lastDay=key; return; }   // Best 1-Step build: restart-safe one trade a day\n   g_lastDay=key;\n')
    t = sub1(t, '// ---------------- Gotobi ----------------\n',
             '// ---------------- Gotobi ----------------\n'
             'bool GtTakenToday(const int key){   // Best 1-Step build: after an EA / terminal restart g_lastDay is lost; one Gotobi trade per UTC day\n'
             '   if(!HistorySelect(TimeCurrent()-2*86400,TimeCurrent()+60)) return true;\n'
             '   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;\n'
             '      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;\n'
             '      MqlDateTime x; TimeToStruct(ToUTC((datetime)HistoryDealGetInteger(d,DEAL_TIME)),x); if(Key(x)==key) return true; }\n'
             '   return false;}\n')
    t = sub1(t, '   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(50);\n',
             '   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(50);\n'
             '   { MqlDateTime n; TimeToStruct(TimeCurrent(),n); if(Key(n)>g_gotobi[ArraySize(g_gotobi)-1]) Print("USDJPY Gotobi: the date table ends ",g_gotobi[ArraySize(g_gotobi)-1],", no more trades; regenerate GotobiDates.mqh (gotobi.py)"); }   // Best 1-Step build\n')
    if noguard:
        t = sub1(t, 'double money=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0;', 'double money=UR_RiskBudget();   // Best 1-Step no guard: installer budget')
        # owner 2026-12-08 (plan A1): "no guard should run the trade no matter what" -> below the broker minimum lot trade the minimum lot (was: skip)
        t = sub1(t, '   double v=MathFloor(money/(-loss)/step)*step; if(v<mn-1e-12) return 0.0; return MathMin(v,mx);',
                 '   if(money<=0.0) return 0.0;\n   double v=MathFloor(money/(-loss)/step)*step; if(v<mn-1e-12){ PrintFormat("USDJPY Gotobi: budget %.2f fits %.4f lots < broker minimum %.2f; trading the minimum lot (risk %.2f)",money,money/(-loss),mn,-loss*mn); return mn; }   // Best 1-Step no guard 2026-12-08\n   return MathMin(v,mx);')
    return t


def gt_inputs():
    v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', gt_text(False), re.M)}
    assert v['InpMagic'] == '26120801' and v['InpStrategy'] == '1' and v['InpStopPips'] == '12.0' and v['InpEntryMinuteUTC'] == '55' and v['InpExitMinuteUTC'] == '90' and v['InpAllDays'] == 'false'
    v.update(InpRiskPercent='0.5', InpServerUTCOffsetHours='0', InpAdaptivePortfolioControls='false'); return v


# 2026-12-08 Nasdaq Efficiency Breakout = Viewer Nasdaq Day Trade Raw 2026-12-08 EXIT version (the NX lane of the profile sims): USTEC M5, NY time, close > rising SMA16,
# 8-bar breakout, Kaufman efficiency ER20 > 0.40, beyond the 14-day noise band, signals 09:40-15:00 NY, stop 2 ATR(14), no target, no trailing, flat 15:55 NY.
NEB_SRC = ROOT / 'Viewer Nasdaq Day Trade Raw 2026-12-08/EA/Viewer Nasdaq Day Trade Research EA.mq5'
NEB = dict(label='Nasdaq Efficiency Breakout', symbol='USTEC', timeframe='M5', period=5)


def neb_text(noguard):
    # Asserted edits; the tester path is unchanged: (1) live broker clock instead of the fixed UTC-offset input, (2) restart-safe flat rule (the old rule closed an open
    # position after an EA restart because g_day is lost; now: close when the position was opened on an earlier NY day = the same trades in the tester),
    # (3) unused InpAdaptivePortfolioControls for the installers' preset checks, (4) no guard only: the risk budget comes from RiskSupport.mqh (still rounded UP).
    t = read(NEB_SRC)
    t = sub1(t, 'datetime Ny(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?4:5)*3600;}',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Best 1-Step build: live = broker clock')
    t = sub1(t, 'input int    InpServerUtcOffsetHours=0;   // Exness server = UTC\n',
             'input int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock\ninput bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    t = sub1(t, 'if(side!=0&&(nm>=InpFlatMin||nm<570||today!=g_day)&&now-g_lastClose>=60)',
             'if(side!=0&&(nm>=InpFlatMin||nm<570||(PositionSelectByTicket(t)&&NyKey((datetime)PositionGetInteger(POSITION_TIME))!=today))&&now-g_lastClose>=60) /* Best 1-Step build: restart-safe */')
    t = sub1(t, '#property description "Research only (2026-12-08).', '#property description "Nasdaq Efficiency Breakout (Best 1-Step build of the 2026-12-08 research EA).')
    if noguard: t = sub1(t, 'double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);', 'double raw=UR_RiskBudget()/MathAbs(one);   // Best 1-Step no guard: installer budget')
    return t


def neb_inputs():
    v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', neb_text(False), re.M)}
    assert v['InpMagic'] == '26120811' and v['InpStopAtr'] == '2.0' and v['InpErMin'] == '0.40' and v['InpBandDays'] == '14' and v['InpFlatMin'] == '955'
    v.update(InpTrail='false', InpRiskPercent='0.5', InpRandomDirection='false', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v   # EXIT version (tested NX lane)


# 2026-12-08 Relative Strength = Relative Strength Raw 2026-12-05 MAIN (USTEC M1 vs the S&P 500 CFD): at 10:00 NY Z = (ln NQ move since the 09:29 close - beta x ES move) /
# (20-day 1m residual sigma x sqrt 30); Z >= 1.25 buy / <= -1.25 sell; stop 0.6 / target 1.0 x 20-day average RTH range; flat 15:58 NY; early-close days skipped.
RS_SRC = ROOT / 'Relative Strength Raw 2026-12-05/EA/Relative Strength Research EA.mq5'
RS = dict(label='Relative Strength', symbol='USTEC', timeframe='M1', period=1)
RS_REF_NAMES = ['US500', 'US500.cash', 'US500cash', 'US500Cash', 'SPX500', 'SP500', 'USA500', 'US500m', 'US500.r', 'SPX500.cash', 'US500.f', 'SPXUSD']


def rs_text(noguard):
    # Asserted edits; the tester path is unchanged: (1) live broker clock instead of the fixed UTC-offset input, (2) restart-safe flat rule (close only a position opened on an
    # earlier NY day) and one trade per NY day from the deal history, (3) the S&P 500 reference symbol is found under the broker's name (US500, US500.cash, SPX500 ...),
    # (4) unused InpAdaptivePortfolioControls for the installers' preset checks, (5) no guard only: the risk budget comes from RiskSupport.mqh (still rounded UP).
    t = read(RS_SRC)
    t = sub1(t, 'datetime Ny(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?4:5)*3600;}',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Best 1-Step build: live = broker clock')
    t = sub1(t, 'input int    InpServerUtcOffsetHours=0;  // Exness server = UTC\n',
             'input int    InpServerUtcOffsetHours=0;  // tester only; live uses the broker clock\ninput bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    t = sub1(t, 'CTrade g_tr; int g_doneDay=0,g_posDay=0; datetime g_lastClose=0;',
             'CTrade g_tr; int g_doneDay=0,g_posDay=0; datetime g_lastClose=0;\nstring g_ref="";   // Best 1-Step build: broker name of the S&P 500 reference')
    t = sub1(t, 'nb=CopyRates(InpRefSymbol,PERIOD_M1,from,checkBarTime,b);', 'nb=CopyRates(g_ref,PERIOD_M1,from,checkBarTime,b);')
    t = sub1(t, 'if(side!=0&&(nm>=InpFlatMinNY||today!=g_posDay)&&now-g_lastClose>=60)',
             'if(side!=0&&(nm>=InpFlatMinNY||(PositionSelectByTicket(t)&&NyKey((datetime)PositionGetInteger(POSITION_TIME))!=today))&&now-g_lastClose>=60) /* Best 1-Step build: restart-safe */')
    t = sub1(t, '   g_doneDay=today;\n   if(EarlyClose(today)){nSkipDay++;return;}',
             '   g_doneDay=today;\n   if(RsTakenToday(today)) return;   // Best 1-Step build: restart-safe one trade per NY day\n   if(EarlyClose(today)){nSkipDay++;return;}')
    t = sub1(t, 'void OnTick(){',
             'bool RsTakenToday(int key){   // Best 1-Step build: after an EA / terminal restart g_doneDay is lost\n'
             '   if(!HistorySelect(TimeCurrent()-2*86400,TimeCurrent()+60))return true;\n'
             '   for(int i=HistoryDealsTotal()-1;i>=0;i--){ulong d=HistoryDealGetTicket(i);if(!d)continue;\n'
             '      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic||HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol||HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN)continue;\n'
             '      if(NyKey((datetime)HistoryDealGetInteger(d,DEAL_TIME))==key)return true;}\n'
             '   return false;}\n'
             'bool RsPickRef(){   // Best 1-Step build: the input name first, then common broker names, also with the chart symbol\'s suffix\n'
             '   string names[]={' + ','.join('"' + n + '"' for n in RS_REF_NAMES) + '};\n'
             '   string suf=""; int dot=StringFind(_Symbol,"."); if(dot>=0) suf=StringSubstr(_Symbol,dot);\n'
             '   if(SymbolSelect(InpRefSymbol,true)){g_ref=InpRefSymbol;return true;}\n'
             '   for(int i=0;i<ArraySize(names);i++){ if(suf!="" && SymbolSelect(names[i]+suf,true)){g_ref=names[i]+suf;return true;} if(SymbolSelect(names[i],true)){g_ref=names[i];return true;} }\n'
             '   return false;}\n'
             'void OnTick(){')
    t = sub1(t, 'int OnInit(){ if(!SymbolSelect(InpRefSymbol,true)) return INIT_FAILED;',
             'int OnInit(){ if(!RsPickRef()){ Print("Relative Strength: no S&P 500 symbol found (tried ",InpRefSymbol," and common names); set InpRefSymbol"); return INIT_FAILED; } Print("Relative Strength: reference ",g_ref);')
    if noguard: t = sub1(t, 'double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);', 'double raw=UR_RiskBudget()/MathAbs(one);   // Best 1-Step no guard: installer budget')
    return t


def rs_inputs():
    v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', rs_text(False), re.M)}
    assert v['InpMagic'] == '26120510' and v['InpZ'] == '1.25' and v['InpStopMult'] == '0.6' and v['InpTargetMult'] == '1.0' and v['InpMode'] == '0' and v['InpLookbackDays'] == '20' and v['InpFlatMinNY'] == '958' and v['InpSide'] == '0'
    v.update(InpRiskPercent='0.5', InpRandomDirection='false', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v   # raw MAIN


def gb_inputs(virtual):
    src = read(GB_SRC); v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', src, re.M)}
    assert v['InpMagic'] == '26120301' and v['InpVirtualStop'] == 'false' and set(GB_PICK) <= set(v)
    v.update(GB_PICK); v.update(InpRiskPercent='0.5', InpAdaptivePortfolioControls='false', InpVirtualStop='true' if virtual else 'false'); return v


def gb_text(noguard):
    t = read(GB_SRC)
    if noguard:
        t = sub1(t, 'double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / MathAbs(one);', 'double raw = UR_RiskBudget() / MathAbs(one);   // Best 1-Step no guard: installer budget')
        # owner 2026-12-08 (plan A1): below the broker minimum lot trade the minimum lot (was: skip)
        t = sub1(t, '   return (v < mn ? 0.0 : v);',
                 '   if(raw <= 0.0) return 0.0;\n   if(v < mn - 1e-12) { PrintFormat("Gold Breakout QL: budget fits %.4f lots < broker minimum %.2f; trading the minimum lot (risk %.2f)", raw, mn, MathAbs(one) * mn); return mn; }   // Best 1-Step no guard 2026-12-08\n   return v;')
    return t


def asia_inputs():
    items = json.loads(read(ROOT / 'Portfolio October 2026 ATR6 2026-11-03/FULL_ITEMS.json'))
    it = next(i for i in items if i['label'] == 'AAA Final Asia Breakout'); v = {k: str(x) for k, x in it['inputs'].items()}
    assert v['InpMagic'] == '290729' and v['InpRewardRisk'] == '3'
    v.update(InpRiskPercent='0.5', InpGridRiskPercent='0.5', InpAdaptivePortfolioControls='false'); return v


NASDAQ_FACTOR_PS = r"""# >>> Calyx Nasdaq 5M risk factor (owner 2026-11-19: "make it ask me what to use") >>>
function Read-CalyxNasdaqFactor([double]$Current, [bool]$NoPrompt) {
    if ($Current -gt 0) { if ([double]::IsNaN($Current) -or $Current -gt 1) { throw 'NasdaqRiskFactor must be above 0 and at most 1.' }; return $Current }
    if ($NoPrompt) { return 0.75 }
    Write-Host ''
    Write-Host 'NASDAQ 5M RISK - Nasdaq 5M decides most of the pass rate. Its risk per trade = your chosen risk x this factor.' -ForegroundColor Cyan
    Write-Host '  1 = 0.75 x  recommended   (FTMO 1-Step at 0.75%: first-try pass 91%, median 54 days with Gold Breakout QL; 93% / 59 d without)'
    Write-Host '  2 = 1.00 x  full risk     (82%, 58 days; 10-EA figures)'
    Write-Host '  3 = 0.50 x  safer         (96%, 61 days; 10-EA figures)'
    Write-Host '  or type your own factor, e.g. 0.6 (between 0.05 and 1). Figures: in-sample simulation, Best 1-Step Add Gold 2026-11-18 / Add Gold Breakout 2026-12-03.' -ForegroundColor Yellow
    $answer = (Read-Host 'Nasdaq 5M risk factor [1]').Trim()
    $factor = 0.0
    switch ($answer) {
        '' { $factor = 0.75 } '1' { $factor = 0.75 } '2' { $factor = 1.0 } '3' { $factor = 0.5 }
        default {
            if (-not [double]::TryParse($answer, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$factor) -or $factor -lt 0.05 -or $factor -gt 1) {
                throw 'Answer 1, 2, 3 or a number between 0.05 and 1 (use a decimal point).'
            }
        }
    }
    Write-Host ('Nasdaq 5M risk factor: {0} x the chosen risk' -f $factor) -ForegroundColor Green
    return $factor
}
# <<< Calyx Nasdaq 5M risk factor <<<
"""


def news_functions():
    m = json.loads(read(NEWS / 'NEWS_GUARD.json')); assert sha(NEWS / 'Calyx News Guard.ex5') == m['ex5_sha256'] and sha(NEWS / 'NewsGuard-Functions.ps1') == m['functions_sha256'], 'Calyx News Guard changed: rerun make_functions.py'
    return read(NEWS / 'NewsGuard-Functions.ps1').replace('\r\n', '\n')


def aaa_graph(path, target, cache):
    """Edge 10 / ORB-only method: copy the include graph, CalyxAdaptiveRiskMultiplier returns the RiskSupport multiplier, then the CNO shim."""
    path = path.resolve()
    if path in cache: return cache[path]
    name = 'src_aaa_' + hashlib.sha256(str(path.relative_to(ROOT)).encode()).hexdigest()[:12] + '.mqh'; cache[path] = name
    text = read(path)
    if 'double CalyxAdaptiveRiskMultiplier(' in text:
        m = re.search(r'double\s+CalyxAdaptiveRiskMultiplier\s*\([^)]*\)\s*\{', text); i = m.end(); depth = 1
        while depth:
            depth += {'{': 1, '}': -1}.get(text[i], 0); i += 1
        text = text[:m.end()] + '\n   return UR_RiskMultiplier();\n' + text[i - 1:]
    text = re.sub(r'#include\s+"([^"]+)"', lambda g: '#include "' + aaa_graph(path.parent / g[1].replace(chr(92), '/'), target, cache) + '"', text)
    write(target / name, cno_text(text)); return name
# 2026-11-17 owner: "build the no opposite trade rule into the EAs and add to profile along side with weekend hold".
# Calyx No Opposite (../Calyx No Opposite): input InpCalyxNoOpposite (default false = the tested order path); the installers ask ON/OFF.
CNO = LIVE / 'Calyx No Opposite'
FIND_PYTHON_PS = r"""# >>> Calyx working-Python finder (2026-11-25) >>>
function Find-CalyxPython {
    # A stale PYTHONHOME / PYTHONPATH makes every python.exe fail with "Failed to import encodings"; clear them for this installer only.
    Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue; Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
    $candidates=[System.Collections.Generic.List[string]]::new()
    foreach($c in @(Get-Command python.exe -All -ErrorAction SilentlyContinue)){ if($c.Source -and $c.Source -notmatch '\\WindowsApps\\'){ $candidates.Add($c.Source) } }
    $py=Get-Command py.exe -ErrorAction SilentlyContinue
    if($py){ try { $p=(& $py.Source -3 -c "import sys;print(sys.executable)" 2>$null | Select-Object -Last 1); if($p){ $candidates.Add(([string]$p).Trim()) } } catch {} }
    foreach($root in @("$env:LOCALAPPDATA\Programs\Python","$env:ProgramFiles","${env:ProgramFiles(x86)}","C:\")){
        if($root -and (Test-Path -LiteralPath $root)){ foreach($d in @(Get-ChildItem -LiteralPath $root -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue)){ $e=Join-Path $d.FullName 'python.exe'; if(Test-Path -LiteralPath $e){ $candidates.Add($e) } } }
    }
    $tried=@()
    foreach($exe in ($candidates | Select-Object -Unique)){
        $out=''
        try { $out=(& $exe -c "import encodings, MetaTrader5; print('CALYX_PY_OK')" 2>&1 | ForEach-Object { [string]$_ }) -join ' ' } catch { $out=[string]$_ }
        if($LASTEXITCODE -eq 0 -and $out -match 'CALYX_PY_OK'){ Write-Host "Python: $exe"; return $exe }
        $short=($out -replace '\s+',' '); if($short.Length -gt 120){ $short=$short.Substring(0,120) }
        $tried+=("{0} -> {1}" -f $exe, $short)
    }
    Write-Host 'No working Python with the MetaTrader5 package was found. Tried:' -ForegroundColor Red
    $tried | ForEach-Object { Write-Host "  $_" }
    throw 'Install Python 3.12 from python.org (tick "Add python.exe to PATH"), then run:  py -3 -m pip install MetaTrader5  and run this BAT again. Nothing installed.'
}
# <<< Calyx working-Python finder <<<
"""

MINLOT_PS = r"""# >>> Calyx minimum-lot fallback (owner 2026-11-25) >>>
function Read-CalyxMinLot([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('OFF','1.5','2','3')) { throw 'MinLot must be OFF, 1.5, 2 or 3.' }; return $Current }
    if ($NoPrompt) { return 'OFF' }
    Write-Host ''
    Write-Host 'MINIMUM LOT - on a small account even the smallest lot (0.01) can risk more than your risk per trade' -ForegroundColor Cyan
    Write-Host '  (example: gold with a wide stop, 0.01 lot = $109 while 0.75% of $10k = $75). What should the guard do then?'
    Write-Host '  OFF = skip the trade (old behaviour)'
    Write-Host '  2   = trade the broker minimum lot if it risks at most 2x your risk per trade   [default, owner 2026-11-25: "minimum lot up to 2x for all bats"; sim 93.5% first try]'
    Write-Host '  1.5 = up to 1.5x (0.5% risk -> at most 0.75%; owner 2026-12-04, Ready for FTMO)'
    Write-Host '  3   = up to 3x'
    Write-Host '  The daily-loss reserve, open-risk caps, margin cap and every other guard limit still apply to that trade.' -ForegroundColor Yellow
    $answer = (Read-Host 'Minimum-lot fallback OFF, 1.5, 2 or 3 [2]').Trim().ToUpperInvariant()
    if (-not $answer) { $answer = '2' }
    if ($answer -notin @('OFF','1.5','2','3')) { throw 'Answer OFF, 1.5, 2 or 3.' }
    Write-Host ('Minimum-lot fallback: {0}' -f $answer)
    return $answer
}
# <<< Calyx minimum-lot fallback <<<
"""

FIRM_PS = r"""# >>> Calyx firm account state (owner 2026-12-08, research plan A5) >>>
function Read-CalyxFirmState([string]$Mode, [double]$Size, [double]$HighWater, [double]$BestDay, [double]$Balance, [bool]$NoPrompt) {
    if (-not $Mode) {
        if ($NoPrompt) { $Mode = if ($Size -gt 0) { 'CONTINUE' } else { 'NEW' } }
        else {
            Write-Host ''
            Write-Host 'ACCOUNT STATE - FTMO measures its limits from the ACCOUNT SIZE and its highest END-OF-DAY balance, not from today''s balance.' -ForegroundColor Cyan
            Write-Host '  NEW      = fresh account, no trades yet (balance = account size)   [default]'
            Write-Host '  CONTINUE = the account has already traded (re-install mid-challenge / funded). You type 3 numbers from FTMO MetriX.'
            $answer = (Read-Host 'NEW or CONTINUE [NEW]').Trim().ToUpperInvariant()
            if (-not $answer) { $answer = 'NEW' }
            if ($answer -notin @('NEW','CONTINUE')) { throw 'Answer NEW or CONTINUE.' }
            $Mode = $answer
        }
    }
    if ($Mode -eq 'NEW') { Write-Host 'Account state: NEW (limits from the current balance)'; return [pscustomobject]@{Mode='NEW';Size=0.0;HighWater=0.0;BestDay=0.0} }
    $inv = [Globalization.CultureInfo]::InvariantCulture
    function Read-Num([string]$q, [double]$def) { $a = (Read-Host $q).Trim(); if (-not $a) { return $def }; $v = 0.0; if (-not [double]::TryParse($a.Replace(',',''), [Globalization.NumberStyles]::Float, $inv, [ref]$v)) { throw "Not a number: $a" }; return $v }
    if ($Size -le 0) { if ($NoPrompt) { throw 'CONTINUE needs -FirmAccountSize.' }; $Size = Read-Num 'FTMO account size, e.g. 10000' 0 }
    if ($Size -le 0) { throw 'Account size must be above 0.' }
    if ($HighWater -le 0) { $def = [Math]::Max($Size, $Balance); if ($NoPrompt) { $HighWater = $def } else { $HighWater = Read-Num ("Highest END-OF-DAY balance so far (MetriX; Enter = {0:N2})" -f $def) $def } }
    if ($BestDay -lt 0) { throw 'Best day cannot be negative.' }
    if (-not $NoPrompt -and $BestDay -eq 0) { $BestDay = Read-Num 'Best single-day PROFIT so far (Enter = 0)' 0 }
    if ($HighWater -lt $Size) { throw 'The highest end-of-day balance cannot be below the account size (FTMO never trails below it).' }
    $floor = $HighWater - 0.10 * $Size
    if ($Balance -le $floor) { throw ("Balance {0:N2} is at or below the FTMO floor {1:N2}: the account is already lost." -f $Balance, $floor) }
    Write-Host ("Account state: CONTINUE - size {0:N2}, highest EOD balance {1:N2}, FTMO floor {2:N2} (room {3:N2}), daily loss limit {4:N2}, target {5:N2}, best day so far {6:N2}" -f $Size, $HighWater, $floor, ($Balance - $floor), (0.03 * $Size), (1.10 * $Size), $BestDay) -ForegroundColor Green
    return [pscustomobject]@{Mode='CONTINUE';Size=$Size;HighWater=$HighWater;BestDay=$BestDay}
}
# <<< Calyx firm account state <<<
"""

FLOOR_PS = r"""# >>> Calyx floor stop (owner 2026-12-04) >>>
function Read-CalyxFloorStop([string]$Current, [bool]$NoPrompt) {
    if ($Current) { return $Current }
    if ($NoPrompt) { return 'ON' }
    Write-Host ''
    Write-Host 'FLOOR BUFFER - stop new trades when equity is within 2% of the FTMO max-loss floor?' -ForegroundColor Cyan
    Write-Host '  ON  (default) = no new entries that could take equity below floor + 2% (protects the account, can leave it stuck near the floor)'
    Write-Host '  OFF = keep trading down to the floor; the account can be lost (owner 2026-12-04: "it is okay to lose the account"). The 2.5% daily stop stays.'
    $answer = (Read-Host 'Floor buffer ON or OFF [ON]').Trim().ToUpperInvariant()
    if (-not $answer) { $answer = 'ON' }
    if ($answer -notin @('ON','OFF')) { throw 'Answer ON or OFF.' }
    Write-Host ('Floor buffer: {0}' -f $answer)
    return $answer
}
# <<< Calyx floor stop <<<
"""

CNO_PS = (
    "# >>> Calyx No Opposite (owner 2026-11-17) >>>\n"
    "function Read-CalyxNoOpposite([string]$Current, [bool]$NoPrompt) {\n"
    "    if ($Current) { if ($Current -notin @('ON','OFF')) { throw 'No-opposite rule must be ON or OFF.' }; return $Current }\n"
    "    if ($NoPrompt) { return 'OFF' }\n"
    "    Write-Host ''\n"
    "    Write-Host 'NO OPPOSITE TRADES (hedging rule)' -ForegroundColor Cyan\n"
    "    Write-Host '  ON  = an EA never opens a trade or places a pending order against an open position on the same symbol (any EA,'\n"
    "    Write-Host '        manual too), and deletes its own pending orders that face one. Use it at FundingPips: a buy and a sell on one'\n"
    "    Write-Host '        symbol at the same time is forbidden hedging there, with no exceptions. Simulation: about 7% fewer trades, ~4% less R.'\n"
    "    Write-Host '  OFF (default) = the tested behaviour; FTMO and The5ers have not restricted it.'\n"
    "    $answer = (Read-Host 'No opposite trades on the same symbol? ON or OFF [OFF]').Trim().ToUpperInvariant()\n"
    "    if (-not $answer) { $answer = 'OFF' }\n"
    "    if ($answer -notin @('ON','OFF')) { throw 'Answer ON or OFF.' }\n"
    "    Write-Host ('No-opposite rule: {0}' -f $answer)\n"
    "    return $answer\n"
    "}\n"
    "# <<< Calyx No Opposite <<<\n")
NG_WRAP = {'nasdaq-5m-candle-momentum': 'current14', '3-way-gold': 'edge10',   # Nasdaq: Current14 source = the verified REPLACE build (Packages/Edge10 Sources reverted to pre-REPLACE, found 2026-11-17)
           'orb-volume-profile-volume-confirmed': 'edge10',
           'usdjpy-london-open-momentum': 'current14', 'ema3': 'current14', 'us100-selective-orb-v3': 'current14', 'xau-rsi-vwap': 'current14'}
NG_SRC = {'edge10': (LIVE / 'Packages/Edge10/Sources', 'Calyx Edge10 - '), 'current14': (BL.CURRENT / 'Sources', 'Calyx Current14 ORB05 - ')}
DIRECT_SEND = r'(?<![.\w:])OrderSend\('


def cno_check():
    m = json.loads(read(CNO / 'CNO.json'))
    assert sha(CNO / 'CNO_Trade.mqh') == m['cno_trade_sha256'] and sha(CNO / 'CalyxNoOpposite.mqh') == m['cno_include_sha256'], 'Calyx No Opposite files changed: rerun make_trade.py and the native tests'


def cno_text(t):
    # no-guard wrappers: CTrade and direct OrderSend go through CalyxNoOppOrderSend (= ::OrderSend while InpCalyxNoOpposite=false)
    t = t.replace('#include <Trade/Trade.mqh>', '#include "CNO_Trade.mqh"')
    return re.sub(DIRECT_SEND, 'CalyxNoOppOrderSend(', t)


def cno_copy(path, target, cache):
    path = path.resolve()
    if path in cache: return cache[path]
    cache[path] = path.name; t = cno_text(read(path))
    for inc in re.findall(r'#include\s+"([^"]+)"', t):
        if inc in ('CNO_Trade.mqh', 'CalyxNoOpposite.mqh') or inc.startswith('../'): continue
        cno_copy(path.parent / inc.replace(chr(92), '/'), target, cache)
    write(target / path.name, t); return path.name


def cno_wrapper(text):
    text = sub1(text, '#include "../RiskSupport.mqh"\n', '#include "../../RiskSupport.mqh"\n#include "CalyxNoOpposite.mqh"   // Best 1-Step 2026-11-17: no-opposite rule\n')
    return sub1(text, 'UR_Heartbeat(InpMagic);UR_StrategyTick();}', 'UR_Heartbeat(InpMagic);CNO_Tick();UR_StrategyTick();}')
# UK100 Monday dip = FTSE Three Setup Raw 2026-10-27 S2, unchanged rules (Monday London day, close < SMA20, RSI < 40, long, 2.5 ATR stop, 2R, 24 h), one per Monday.
FTSE_SRC = ROOT / 'FTSE Three Setup Raw 2026-10-27/EA/FTSE Three Setup Research EA.mq5'
FTSE_INPUTS = dict(json.loads(read(ROOT / 'FTSE Three Setup Raw 2026-10-27/run-config.json'))['common_inputs'])
FTSE_INPUTS.update(InpSetup1='false', InpSetup2='true', InpSetup3='false', InpRiskPercent='0.5')
UK = dict(label='UK100 Monday Dip', symbol='UK100', timeframe='H1', period=60)
UK_ALIASES = ['UK100', 'UK100CASH', 'FTSE100', 'FTSE', 'UKX', 'UK100CFD', 'GBR100']


def ftse_text(noguard):
    # Asserted edits; the tester path is unchanged: (1) live broker clock instead of the UTC-server input, (2) unused InpAdaptivePortfolioControls for the
    # installers' preset checks, (3) no guard only: the risk budget comes from RiskSupport.mqh (installer % of equity or fixed USD).
    t = read(FTSE_SRC)
    t = sub1(t, 'datetime Utc(datetime server){return server-(datetime)((long)InpServerUtcOffsetHours*3600);}',
             'int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}\n'
             'datetime Utc(datetime server){return server-(datetime)SrvOffSec();}   // Best 1-Step build: live = broker clock')
    t = sub1(t, 'input int    InpServerUtcOffsetHours=0;  // Exness server = UTC\n',
             'input int    InpServerUtcOffsetHours=0;  // tester only; live uses the broker clock\ninput bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    if noguard: t = sub1(t, 'double goal=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;', 'double goal=UR_RiskBudget();   // Best 1-Step no guard: installer budget')
    return t


def ftse_include(target, shim, noguard):
    t = ftse_text(noguard)
    if shim:
        t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t)
    name = 'src_b1_uk100-monday-dip.mqh'; write(target / name, t); return name


def guard_text():
    g = read(F1S / 'CalyxFTMOGuard.mqh'); assert sha(F1S / 'CalyxFTMOGuard.mqh') == json.loads(read(F1S / 'PACKAGE.json'))['guard_sha'], 'ftmo 1_step guard altered'
    g = sub1(g, 'return "F1S"+IntegerToString(FTMOExpectedLogin)', 'return "' + TAG + '"+IntegerToString(FTMOExpectedLogin)')
    g = sub1(g, '#define CALYX_PROP_READY_GUARD\n', '#define CALYX_PROP_READY_GUARD\n#include "CalyxNoOpposite.mqh"   // Best 1-Step 2026-11-17: no-opposite rule (InpCalyxNoOpposite), checked inside the guard lock\n')
    g = sub1(g, 'input double FTMORiskCapPercent=0.5;', 'input double FTMOEntryRiskFactor=1.0; // Best 1-Step 2026-11-18: entry size factor for this chart only (Nasdaq 5M 0.75); total / symbol caps unchanged\ninput double FTMORiskCapPercent=0.5;')
    g = sub1(g, 'double FTMORiskCap(){return FTMOReferenceBalance*FTMORiskCapPercent/100.0;}', 'double FTMORiskCap(){return FTMOReferenceBalance*FTMORiskCapPercent/100.0*MathMax(0.05,MathMin(1.0,FTMOEntryRiskFactor));}')
    # 2026-11-25 owner: "risk broker min when this issue happens" (EMA3: 0.01 lot = $109 > $75 budget on a $10k FTMO 1-Step, so the guard skipped it).
    if 'FTMOMinLotMaxMultiple' not in g:   # 2026-11-25 rollout: newer ftmo 1_step guards already carry the fallback (Min Lot Rollout 2026-11-25)
      g = sub1(g, 'input double FTMOSymbolRiskMultiple=3.0;', 'input double FTMOMinLotMaxMultiple=0.0; // 2026-11-25: if even the broker minimum lot risks more than the budget, trade the minimum lot when it risks at most this x the per-entry cap; 0 = skip (old rule). Installer: OFF / 2 / 3\ninput double FTMOSymbolRiskMultiple=3.0;')
      g = sub1(g, '   if(volume<SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN)-1e-9)return FTMOReject(result,"minimum lot exceeds budget");\n   double risk=unit*volume;\n   if(risk>FTMORiskCap()+1e-7)return FTMOReject(result,"risk rounding");',
             '   double vmin=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),cap_used=FTMORiskCap();\n'
             '   if(volume<vmin-1e-9) {   // Best 1-Step 2026-11-25: broker minimum lot fallback; every other guard limit below still applies\n'
             '      if(FTMOMinLotMaxMultiple<=0 || FTMOAllocationBudget()<=0 || vmin<=0 || r.volume<vmin-1e-9 || unit*vmin>FTMOMinLotMaxMultiple*FTMORiskCap()+1e-7)\n'
             '         return FTMOReject(result,"minimum lot exceeds budget");\n'
             '      volume=vmin;cap_used=FTMOMinLotMaxMultiple*FTMORiskCap();\n'
             '      Print("FTMO 1-Step: minimum lot ",DoubleToString(vmin,2)," used, risk ",DoubleToString(unit*vmin,2)," vs budget ",DoubleToString(FTMOAllocationBudget(),2));\n'
             '   }\n'
             '   double risk=unit*volume;\n   if(risk>cap_used+1e-7)return FTMOReject(result,"risk rounding");')
    # 2026-12-04 owner: "keep trading even if we reach the guard floor, it's okay to lose the account" + accept FTMO reward withdrawals (old: fail closed -> one reward, then no entries)
    g = sub1(g, 'input double FTMO1BestDayCapPercent=4.5;   // guard: no new entries today once today P&L >= this (0 = off)\n',
             'input double FTMO1BestDayCapPercent=4.5;   // guard: no new entries today once today P&L >= this (0 = off)\n'
             'input bool   FTMO1FloorStop=true;        // 2026-12-04: false = no floor-buffer entry stop (equity may fall to the firm floor; the account can be lost). Installer: -FloorStop\n'
             'input bool   FTMOAcceptWithdrawals=true;  // 2026-12-04: a balance WITHDRAWAL after deployment (FTMO reward) re-bases the trailing high-water mark instead of failing closed; deposits still fail closed\n')
    g = sub1(g, '         if(deployed && MathAbs(net)>0.001)return false;\n',
             '         if(deployed && MathAbs(net)>0.001) {\n'
             '            if(!(FTMOAcceptWithdrawals && type==DEAL_TYPE_BALANCE && net<0))return false;\n'
             '            if(cur>=0 && FTMODay(when)!=cur){hwm=MathMax(hwm,FTMOReferenceBalance+cum);best=MathMax(best,day_net);cur=FTMODay(when);day_net=0;}\n'
             '            cum+=net;hwm=FTMOReferenceBalance+cum;   // reward paid out: FTMO resets the trailing max loss to the balance after the payout (not part of the daily P&L)\n'
             '            continue;\n'
             '         }\n')
    g = sub1(g, 'if(projected<FTMOEquityBuffer() || anchor-projected>FTMODailyReserve())', 'if((FTMO1FloorStop && projected<FTMOEquityBuffer()) || anchor-projected>FTMODailyReserve())')
    # 2026-12-08 owner (research plan A5): a re-install mid-challenge re-based every FTMO limit on today's balance, so the guard floor could sit below FTMO's real
    # trailing floor. Three inputs (0 = old behaviour): the firm account size, FTMO's highest end-of-day balance so far, the best day so far. The firm limits
    # (max loss, daily loss, buffer / reserve, target, best-day rule / cap) use the firm account size; per-trade risk still uses the install balance.
    g = sub1(g, 'input bool   FTMOAcceptWithdrawals=true;',
             'input double FTMOInitialBalance=0.0;   // 2026-12-08: firm account size when CONTINUING an account (0 = FTMOReferenceBalance); FTMO limits are % of this\n'
             'input double FTMO1HighWaterSeed=0.0;   // 2026-12-08: FTMO highest end-of-day balance before this install (0 = none)\n'
             'input double FTMO1BestDaySeed=0.0;     // 2026-12-08: best single-day profit before this install (0 = none)\n'
             'double FTMOInitial(){return FTMOInitialBalance>0?FTMOInitialBalance:FTMOReferenceBalance;}\n'
             'input bool   FTMOAcceptWithdrawals=true;')
    g = sub1(g, 'double FTMODailyReserve(){return FTMOReferenceBalance*FTMO1DailyReservePercent/100.0;}', 'double FTMODailyReserve(){return FTMOInitial()*FTMO1DailyReservePercent/100.0;}')
    g = sub1(g, 'return MathMax(FTMOReferenceBalance,GlobalVariableCheck(k)?GlobalVariableGet(k):0.0);}', 'return MathMax(MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed),GlobalVariableCheck(k)?GlobalVariableGet(k):0.0);}')
    g = sub1(g, 'double FTMOHardFloor(){return FTMO1HighWater()-FTMOReferenceBalance*FTMO1MaxLossPercent/100.0;}', 'double FTMOHardFloor(){return FTMO1HighWater()-FTMOInitial()*FTMO1MaxLossPercent/100.0;}')
    g = sub1(g, 'double FTMOEquityBuffer(){return FTMOHardFloor()+FTMOReferenceBalance*FTMO1FloorBufferPercent/100.0;}', 'double FTMOEquityBuffer(){return FTMOHardFloor()+FTMOInitial()*FTMO1FloorBufferPercent/100.0;}')
    g = sub1(g, 'double FTMODailyHardLoss(){return FTMOReferenceBalance*FTMO1DailyLossPercent/100.0;}', 'double FTMODailyHardLoss(){return FTMOInitial()*FTMO1DailyLossPercent/100.0;}')
    g = sub1(g, 'double delta=0,cum=0,day_net=0,best=0,hwm=FTMOReferenceBalance;int cur=-1;', 'double delta=0,cum=0,day_net=0,best=MathMax(0.0,FTMO1BestDaySeed),hwm=MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);int cur=-1;')
    g = sub1(g, 'double target=FTMOReferenceBalance*(1.0+FTMO1TargetPercent/100.0);\n   if(FTMOPhase==1 && balance>=target && ftmo1_best_day<=0.5*(balance-FTMOReferenceBalance)+0.005)',
             'double target=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0);\n   if(FTMOPhase==1 && balance>=target && ftmo1_best_day<=0.5*(balance-FTMOInitial())+0.005)')
    g = sub1(g, 'equity-anchor>=FTMOReferenceBalance*FTMO1BestDayCapPercent/100.0', 'equity-anchor>=FTMOInitial()*FTMO1BestDayCapPercent/100.0')
    g = sub1(g, 'initial balance %.2f; Prague daily reset; news OFF. Gaps/broker failures remain possible.",FTMORiskCap(),FTMOExpectedCurrency,FTMOReferenceBalance);',
             'initial balance %.2f (firm size %.2f, floor %.2f); Prague daily reset; news OFF. Gaps/broker failures remain possible.",FTMORiskCap(),FTMOExpectedCurrency,FTMOReferenceBalance,FTMOInitial(),FTMOHardFloor());')
    return FR.guard(OP.guard(AF.guard(GS.guard(sub1(g, '   if(entry && !FTMOAdmit(r,result)){FileClose(lock);return false;}',
                '   if(entry && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol)){FileClose(lock);return FTMOReject(result,"news window on "+r.symbol);}\n'
                '   if(entry && InpCalyxNoOpposite && CNO_OppositeOpen(r.symbol,CNO_Dir(r.type))){FileClose(lock);return FTMOReject(result,"no-opposite rule: opposite position open on "+r.symbol);}\n'
                '   if(entry && !FTMOAdmit(r,result)){FileClose(lock);return false;}')))))


def build_guarded(anyb, edge):
    root = HERE / '1-Step'; pkg = root / 'package'
    for d in (pkg, root / 'EAs', root / 'Sets'):
        if d.exists(): shutil.rmtree(d)                  # this profile's own generated folders only
        d.mkdir(parents=True)
    guard = guard_text(); write(root / 'CalyxFTMOGuard.mqh', guard); write(pkg / 'CalyxFTMOGuard.mqh', guard)
    cno_check(); shutil.copy2(CNO / 'CalyxNoOpposite.mqh', root / 'CalyxNoOpposite.mqh'); shutil.copy2(CNO / 'CalyxNoOpposite.mqh', pkg / 'CalyxNoOpposite.mqh')
    for f in (ANY / 'package').iterdir():
        if f.suffix == '.mqh' and f.name != 'CalyxFTMOGuard.mqh': shutil.copy2(f, pkg / f.name)
    # 2026-12-11 C1 (CoTrader audit): the any-broker copy sized every account as $10k (10000/equity); the guard now cuts the real request to the cap
    c1 = pkg / 'src_75fa4ea168c0.mqh'; write(c1, sub1(read(c1), '   return equity>0 ? 10000.0/equity : 0.0;', '   return equity>0 ? 1.0 : 0.0;   // C1 2026-12-11: size on the real account (was 10000.0/equity = always $10k)'))
    entries = []; magics = {}; cache = {}
    for slug in SLUGS:
        stem = f'{TAG}-{slug}'
        if slug in C9.FROM_ANY:
            e = next(x for x in anyb['entries'] if x['slug'] == slug); label, symbol, timeframe = e['label'], e['symbol'], e['timeframe']
            write(pkg / f'{stem}.mq5', read(ANY / 'package' / (Path(e['expert']).stem + '.mq5'))); values = set_values(ANY / 'package' / e['settings']); source = ('FTMO-AnyBroker', e['expert'], e['settings'])
        elif slug in C9.FROM_EDGE:
            e = next(x for x in edge['entries'] if x['key'] == slug); label, symbol, timeframe = C9.FROM_EDGE[slug]; assert e['canonical'] == symbol
            include = C9.graph_copy(Path(e['production_source']), pkg, cache, True, C9.virtual_stop if slug == 'sell-nasdaq-15min' else None)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#define OnTimer FTMO_StrategyTimer\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n#undef OnTimer\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            if re.search(r'void\s+OnTimer\s*\(', C9.expansion(pkg, include)): code += 'void OnTimer(){ if(FTMOPulse())FTMO_StrategyTimer(); }\n'
            write(pkg / f'{stem}.mq5', code); values = {k: str(v) for k, v in e['inputs'].items()}; source = ('Edge10', e['production_source'], e['settings'])
            if slug == 'sell-nasdaq-15min': assert 'trade.SellStop(' not in read(pkg / include)
        elif slug == 'uk100-monday-dip':
            label, symbol, timeframe = UK['label'], UK['symbol'], UK['timeframe']; include = ftse_include(pkg, True, False)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = dict(FTSE_INPUTS, InpAdaptivePortfolioControls='false'); source = ('research (FTSE S2, Best 1-Step edits)', str(FTSE_SRC), 'FTSE run-config S2')
        elif slug == 'asia-breakout':
            label, symbol, timeframe = ASIA['label'], ASIA['symbol'], ASIA['timeframe']; include = C9.graph_copy(ASIA_SRC, pkg, cache, True)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#define OnTimer FTMO_StrategyTimer\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n#undef OnTimer\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            if re.search(r'void\s+OnTimer\s*\(', C9.expansion(pkg, include)): code += 'void OnTimer(){ if(FTMOPulse())FTMO_StrategyTimer(); }\n'
            write(pkg / f'{stem}.mq5', code); values = asia_inputs(); source = ('AAA Final engine (Full EA preset)', str(ASIA_SRC), 'FULL_ITEMS.json')
            assert 'AAA_SendPending' not in read(ASIA_SRC) and 'AAA_SendMarket' in read(ASIA_SRC.parent / 'AAA_Final_Strategy_Engine.mqh')
        elif slug == 'gold-breakout-ql':
            label, symbol, timeframe = GB['label'], GB['symbol'], GB['timeframe']; include = C9.graph_copy(GB_SRC, pkg, cache, True, GS.gbql)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            assert not re.search(r'void\s+OnTimer\s*\(', C9.expansion(pkg, include))
            write(pkg / f'{stem}.mq5', code); values = gb_inputs(False); source = ('Gold Breakout QL v1.21 (real stop orders through the guard, 2026-12-09)', str(GB_SRC), 'FINAL.json pick A')
        elif slug == 'morning-momentum':
            label, symbol, timeframe = MOM['label'], MOM['symbol'], MOM['timeframe']; t = mom_text(False)
            t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t); include = 'src_b1_morning-momentum.mqh'; write(pkg / include, t)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = mom_inputs(); source = ('Twin Continuation MOM (Best 1-Step edits)', str(MOM_SRC), 'raw MOM: InpSwing=false')
        elif slug == 'usdjpy-gotobi':
            label, symbol, timeframe = GT['label'], GT['symbol'], GT['timeframe']; t = gt_text(False)
            t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t); include = 'src_b1_usdjpy-gotobi.mqh'; write(pkg / include, t)
            shutil.copy2(GT_SRC.parent / 'GotobiDates.mqh', pkg / 'GotobiDates.mqh')
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            assert not re.search(r'void\s+OnTimer\s*\(', t)
            write(pkg / f'{stem}.mq5', code); values = gt_inputs(); source = ('USDJPY Gotobi MAIN (Best 1-Step edits)', str(GT_SRC), 'raw MAIN: InpStrategy=1')
        elif slug == NB.SLUG:
            label, symbol, timeframe = NB.INFO['label'], NB.INFO['symbol'], NB.INFO['timeframe']; include = 'src_b1_noise-band-nasdaq.mqh'; write(pkg / include, NB.text(False))
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = NB.inputs(); source = ('Noise Band QL2 NQ_MAIN (Best 1-Step edits, noiseband.py)', str(NB.SRC), 'raw NQ_MAIN')
        elif slug == RB.SLUG:
            label, symbol, timeframe = RB.INFO['label'], RB.INFO['symbol'], RB.INFO['timeframe']; include = 'src_b1_range-breakout-gold.mqh'; write(pkg / include, RB.text(False))
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = RB.inputs(False); source = ('Range Breakout Gold CRB (Best 1-Step edits, rangebreak.py; guarded = virtual stop)', str(RB.SRC), 'research CRB + InpClockMode 1 (parity 1,764 / 1,764)')
        elif slug == NF.SLUG:
            label, symbol, timeframe = NF.INFO['label'], NF.INFO['symbol'], NF.INFO['timeframe']; include = 'src_b1_gold-nightfollow-b.mqh'; write(pkg / include, NF.text(False))
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = NF.inputs(False); source = ('Gold NightFollow B live (Best 1-Step edits, nightfollow.py)', str(NF.SRC), 'stage B research + live edits (parity 1,778 / 1,778)')
        elif slug == DC.SLUG:
            label, symbol, timeframe = DC.INFO['label'], DC.INFO['symbol'], DC.INFO['timeframe']; include = 'src_b1_donchian-scalper.mqh'; write(pkg / include, DC.text(False))
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = DC.inputs(); source = ('Donchian Scalper MAIN (Best 1-Step edits, donchian.py)', str(DC.SRC), 'raw MAIN + InpTrailMinStepPct 10')
        elif slug == 'relative-strength':
            label, symbol, timeframe = RS['label'], RS['symbol'], RS['timeframe']; t = rs_text(False)
            t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t); include = 'src_b1_relative-strength.mqh'; write(pkg / include, t)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            assert not re.search(r'void\s+OnTimer\s*\(', t)
            write(pkg / f'{stem}.mq5', code); values = rs_inputs(); source = ('Relative Strength MAIN (Best 1-Step edits)', str(RS_SRC), 'raw MAIN')
        elif slug == 'nasdaq-efficiency-breakout':
            label, symbol, timeframe = NEB['label'], NEB['symbol'], NEB['timeframe']; t = neb_text(False)
            t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t); include = 'src_b1_nasdaq-efficiency-breakout.mqh'; write(pkg / include, t)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            assert not re.search(r'void\s+OnTimer\s*\(', t)
            write(pkg / f'{stem}.mq5', code); values = neb_inputs(); source = ('Viewer Nasdaq Day Trade EXIT (Best 1-Step edits)', str(NEB_SRC), 'raw EXIT: InpTrail=false')
        else:
            r = P4.RESEARCH[slug]; label, symbol, timeframe = r['label'], r['symbol'], r['timeframe']; include = P4.flat_include(slug, pkg, True, False)
            code = ('#property strict\n#include "CalyxFTMOGuard.mqh"\n#define OnInit FTMO_StrategyInit\n#define OnTick FTMO_StrategyTick\n#include "' + include + '"\n#undef OnInit\n#undef OnTick\n'
                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\n')
            write(pkg / f'{stem}.mq5', code); values = dict(r['inputs'], InpAdaptivePortfolioControls='false'); source = ('research (P4 edits)', str(r['source']), 'p7.py NEW inputs')
        AF.sources(pkg); compile_ea(pkg / f'{stem}.mq5')   # 2026-12-11 audit fixes H9 / H10 / H12 in the strategy sources
        assert values['InpRiskPercent'] == '0.5' and values.get('InpAdaptivePortfolioControls') == 'false', slug
        if slug == 'us100-selective-orb-v3': assert values['InpRewardRisk'] == '0.5'
        if slug == 'gold-breakout-ql': assert values['InpVirtualStop'] == 'false'   # 2026-12-09: real stop orders, admitted by the guard (FTMOAllowStopOrders)
        if slug == '3-way-gold':
            assert values['InpMarketEntries'] == 'true'; values.update(InpEnableMomentum='false', InpEnableBreakout='true', InpEnableTurnOfMonth='false')
        if slug == 'nasdaq-5m-candle-momentum': values['InpRequireDIAgreement'] = 'false'          # tested DI OFF (pool stream); the installer asks
        if slug == 'nasdaq-5m-candle-momentum': values.update(NAS_TRAIL)   # 2026-12-24 owner: EMA120 trail from +0.5R (Nasdaq 5M QuantLab Video 2026-12-24/TRAIL.json)
        if slug == 'usdjpy-london-open-momentum': assert values['InpRequireDIAgreement'] == 'true'    # tested DI ON (Core 9 stream)
        values.update(FTMOAllocationMode='1', FTMOAllocationValue='0.5', FTMOPhase='1', **C9.UNARMED); values.update(C9.RULES_1STEP); values['InpCalyxNoOpposite'] = 'false'; values['InpCalyxNewsBlock'] = 'false'; values['FTMOEntryRiskFactor'] = '1.0'; values['FTMOMinLotMaxMultiple'] = '0.0'; values['FTMO1FloorStop'] = 'true'; values['FTMOAcceptWithdrawals'] = 'true'; values['FTMOInitialBalance'] = '0.0'; values['FTMO1HighWaterSeed'] = '0.0'; values['FTMO1BestDaySeed'] = '0.0'
        if slug == 'gold-breakout-ql': values.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=values['InpMagic'], FTMOStopOrdersNoChecks='true')   # owner 2026-12-09: "always placed no matter what"
        magic = values.get('InpMagic') or values.get('InpMagicBase'); assert magic and magic not in magics, ('magic clash', slug, magic); magics[magic] = slug
        write(pkg / f'{stem}.set', '\n'.join(f'{k}={v}' for k, v in values.items()) + '\n')
        shutil.copy2(pkg / f'{stem}.ex5', root / 'EAs' / f'{stem}.ex5'); shutil.copy2(pkg / f'{stem}.set', root / 'Sets' / f'{stem}.set')
        entries.append(dict(slug=slug, label=label, symbol=symbol, timeframe=timeframe, expert=f'{stem}.ex5', settings=f'{stem}.set', magic=magic, source_package=source[0], source_expert=source[1], source_settings=source[2], expert_sha=sha(pkg / f'{stem}.ex5'), settings_sha=sha(pkg / f'{stem}.set')))
    files = {p.name: sha(p) for p in pkg.iterdir() if p.is_file() and p.suffix != '.log'}
    out = dict(version=f'{VERSION}-1-Step', ruleset='FTMO_1STEP', entries=entries, news_enabled=False, currency_mode='ACCOUNT_CURRENCY', hedging_required=True, reference_mode='FRESH_BASELINE_EVERY_RUN', default_phase='Challenge',
               risk_cap_fraction=0.005, total_risk_fraction=0.0225, symbol_risk_fraction=0.015, strategy_risk_percent='0.5 (installer: 1.5x the chosen risk, max 5)', nasdaq_di_default='OFF', usdjpy_di_default='ON',
               sell_nasdaq='stop held in the EA, sold at market (these guards refuse pending orders)', research_eas='overnight-bias-orb: research source with the asserted P4 edits (../P4/build.py); uk100-monday-dip: FTSE S2 raw EA with the asserted edits in this build.py',
               guard_sha=sha(root / 'CalyxFTMOGuard.mqh'), guard_state_prefix=TAG, source_package=dict(name=ANY.name, version=anyb['version'], guard_sha=anyb['guard_sha']), files=files)
    write(root / 'PACKAGE.json', json.dumps(out, indent=2) + '\n'); print('Built 1-Step', len(entries), 'EAs', flush=True)


ROSTER = ',\n        '.join(', '.join(f"'{x}'" for x in SLUGS[i:i + 4]) for i in range(0, len(SLUGS), 4))


def installer():
    s = C9.installer_1step().replace('\r\n', '\n')
    s, n = re.subn(r"\$expected=@\('[^)]*\)", lambda m: '$expected=@(' + ROSTER + ')', s, count=1); assert n == 1
    for a, b in [("[ValidateSet('ON','OFF')][string]$NasdaqDIFilter='ON',", "[ValidateSet('ON','OFF')][string]$NasdaqDIFilter='ON',"),   # 2026-12-14 owner: Nasdaq DI ON by default
                 ("# Core 9 2026-11-05: nine EAs with the FTMO 1-Step guard", "# Best 1-Step 2026-11-18: Core 9 without Sell Nasdaq / XAU Squeeze + Overnight Bias ORB + UK100 Monday dip + Asia Breakout, ten EAs (Gold Band Wave + XAU Squeeze removed 2026-11-17; Asia Breakout added, Nasdaq 5M 0.75x, news guard 2026-11-18) with the FTMO 1-Step guard; 2026-12-03: + Gold Breakout QL (A); 2026-12-04: + Morning Momentum; 2026-12-08: + USDJPY Gotobi; 2026-12-08: + Nasdaq Efficiency Breakout, UK100 Monday dip removed;, twelve EAs (Relative Strength removed 2026-12-15; 3 Way Gold replaced by the Gold Donchian Scalper 2026-12-21)"),
                 ("# GENERATED by Core 9/build.py from ftmo 1_step/Install-FTMO1Step.ps1; do not edit by hand.", "# GENERATED by Best 1-Step/build.py (via Core 9/build.py) from ftmo 1_step/Install-FTMO1Step.ps1; do not edit by hand."),
                 ("if($manifest.entries.Count -ne 9 -or", f"if($manifest.entries.Count -ne {len(SLUGS)} -or"),
                 ("        $answer=(Read-Host 'Nasdaq 5M DI filter ON or OFF [ON]').Trim().ToUpperInvariant()\n        if(-not $answer){$answer='ON'}\n",
                  "        $answer=(Read-Host 'Nasdaq 5M DI filter ON or OFF (recommended ON) [ON]').Trim().ToUpperInvariant()\n        if(-not $answer){$answer='ON'}\n"),
                 ("3 Way Gold breakout only", "Gold Donchian Scalper / Overnight Bias ORB + Gold Breakout QL + Morning Momentum + USDJPY Gotobi + Nasdaq Efficiency Breakout / Nasdaq 5M risk factor asked"),
                 ("USDJPY=@('USDJPY')}", "USDJPY=@('USDJPY');UK100=@(" + ','.join("'" + a + "'" for a in UK_ALIASES) + ")}"),
                 ("Nasdaq DI default ON.", "Nasdaq DI default ON.")]:
        s = sub1(s, a, b)
    for a, b in [('Calyx-Core9-1Step-', 'Calyx-Best1Step-'), ('CORE9 1STEP', 'BEST1STEP'), ('.core9-1step-backup-', '.best1step-backup-'), ('CORE 9', 'BEST 1-STEP'), ('Core 9', 'Best 1-Step'),
                 ('nine guarded EAs', WORD + ' guarded EAs'), ('nine EAs', WORD + ' EAs'), ('all nine charts', 'all ' + WORD + ' charts'), ('PASS: 9 integrity', f'PASS: {len(SLUGS)} integrity')]:
        assert a in s, a; s = s.replace(a, b)
    for bad in ('Core9', 'CORE9', 'core9') + (('nine',) if WORD != 'nine' else ()): assert bad not in s, bad
    # 2026-11-11 owner: ask for each EA (Select-CalyxEntries in Calyx-InstallChoices.ps1 / Calyx-SelectEAs.ps1)
    s = sub1(s, "[ValidateSet('','ON','OFF')][string]$WeekendFlat='',", "[string[]]$SkipEAs=@(),\n    [ValidateSet('','ON','OFF')][string]$WeekendFlat='',")
    s = sub1(s, "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)\n",
             "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)\n"
             "$selectedEntries=@(Select-CalyxEntries @($manifest.entries) $SkipEAs ([bool]($ValidateOnly -or -not $Interactive)) 'slug' 'label' 'symbol')   # owner 2026-11-11: one by one\n")
    s = sub1(s, "[ValidateSet('','ON','OFF')][string]$WeekendFlat='',", "[ValidateSet('','ON','OFF')][string]$WeekendFlat='',\n    [ValidateSet('','ON','OFF')][string]$NoOpposite='',")
    s = sub1(s, "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n", CNO_PS + "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n")
    s = sub1(s, "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)\n",
             "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)\n$NoOpposite=Read-CalyxNoOpposite $NoOpposite ([bool]$ValidateOnly)   # Calyx No Opposite (2026-11-17)\n")
    s = sub1(s, "$inputs['FTMOTotalRiskMultiple']=Get-CalyxCapMultiple $TotalRiskCap;$inputs['FTMOSymbolRiskMultiple']=Get-CalyxCapMultiple $SymbolRiskCap",
             "$inputs['FTMOTotalRiskMultiple']=Get-CalyxCapMultiple $TotalRiskCap;$inputs['FTMOSymbolRiskMultiple']=Get-CalyxCapMultiple $SymbolRiskCap;$inputs['InpCalyxNoOpposite']=if($NoOpposite -eq 'ON'){'true'}else{'false'}")
    s = sub1(s, "Nasdaq DI: $NasdaqDIFilter; USDJPY DI: $UsdJpyDIFilter`r`n", "Nasdaq DI: $NasdaqDIFilter; USDJPY DI: $UsdJpyDIFilter`r`nNo-opposite rule: $NoOpposite`r`nNews guard: $NewsGuard; Nasdaq 5M risk factor: $NasdaqRiskFactor`r`n")
    # 2026-11-18: news guard + Nasdaq 5M entry factor
    s = sub1(s, "[ValidateSet('','ON','OFF')][string]$NoOpposite='',", "[ValidateSet('','ON','OFF')][string]$NoOpposite='',\n    [ValidateSet('','OFF','2','5')][string]$NewsGuard='',\n    [double]$NasdaqRiskFactor=0,")   # 0 = ask (Enter = 0.75)
    s = sub1(s, "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n", NASDAQ_FACTOR_PS + news_functions() + "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n")
    s = sub1(s, "$NoOpposite=Read-CalyxNoOpposite $NoOpposite ([bool]$ValidateOnly)   # Calyx No Opposite (2026-11-17)\n",
             "$NoOpposite=Read-CalyxNoOpposite $NoOpposite ([bool]$ValidateOnly)   # Calyx No Opposite (2026-11-17)\n"
             "$NewsGuard=Read-CalyxNewsGuard $NewsGuard ([bool]$ValidateOnly) $(if($Phase -eq 'Funded'){'2'}else{'OFF'})   # Calyx News Guard (2026-11-18): FTMO funded Standard = 2 min; challenges exempt\n"
             "$NasdaqRiskFactor=Read-CalyxNasdaqFactor $NasdaqRiskFactor ([bool]$ValidateOnly)   # asked; Enter = 0.75 (2026-11-19)\n")
    s = sub1(s, ";$inputs['InpCalyxNoOpposite']=if($NoOpposite -eq 'ON'){'true'}else{'false'}",
             ";$inputs['InpCalyxNoOpposite']=if($NoOpposite -eq 'ON'){'true'}else{'false'};$inputs['InpCalyxNewsBlock']=if($NewsGuard -ne 'OFF'){'true'}else{'false'}"
             ";$inputs['FTMOEntryRiskFactor']=if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){$NasdaqRiskFactor.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)}else{'1.0'}")
    s = sub1(s, "Add-CalyxWeekendFlatChart $WeekendFlat $profile $dataRoot ([string]$portfolio[0].BrokerSymbol) ''   # Calyx Weekend Flat (2026-11-11)\n",
             "Add-CalyxWeekendFlatChart $WeekendFlat $profile $dataRoot ([string]$portfolio[0].BrokerSymbol) ''   # Calyx Weekend Flat (2026-11-11)\n"
             "Add-CalyxNewsGuardChart $NewsGuard $profile $dataRoot ([string]$portfolio[0].BrokerSymbol) ''   # Calyx News Guard (2026-11-18)\n")
    # 2026-11-25: minimum-lot fallback question (-MinLot OFF / 2 / 3; ValidateOnly / non-interactive = OFF)
    s = sub1(s, "    [double]$NasdaqRiskFactor=0,", "    [double]$NasdaqRiskFactor=0,\n    [ValidateSet('','OFF','1.5','2','3')][string]$MinLot='',\n    [ValidateSet('','ON','OFF')][string]$FloorStop='',")
    s = sub1(s, "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n", MINLOT_PS + FLOOR_PS + "$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)\n")
    s = sub1(s, "$NasdaqRiskFactor=Read-CalyxNasdaqFactor $NasdaqRiskFactor ([bool]$ValidateOnly)   # asked; Enter = 0.75 (2026-11-19)\n",
             "$NasdaqRiskFactor=Read-CalyxNasdaqFactor $NasdaqRiskFactor ([bool]$ValidateOnly)   # asked; Enter = 0.75 (2026-11-19)\n"
             "$MinLot=Read-CalyxMinLot $MinLot ([bool]$ValidateOnly)   # minimum-lot fallback (2026-11-25)\n$FloorStop=Read-CalyxFloorStop $FloorStop ([bool]$ValidateOnly)   # floor buffer ON / OFF (2026-12-04)\n")
    s = sub1(s, "{$NasdaqRiskFactor.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)}else{'1.0'}",
             "{$NasdaqRiskFactor.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)}else{'1.0'};$inputs['FTMOMinLotMaxMultiple']=if($MinLot -eq 'OFF'){'0.0'}else{$MinLot};$inputs['FTMO1FloorStop']=if($FloorStop -eq 'OFF'){'false'}else{'true'}")
    s = sub1(s, "Nasdaq 5M risk factor: $NasdaqRiskFactor`r`n", "Nasdaq 5M risk factor: $NasdaqRiskFactor`r`nMinimum-lot fallback: $MinLot`r`nFloor buffer: $FloorStop; reward withdrawals accepted (trailing floor re-based)`r`n")
    # 2026-12-08 (A5): NEW / CONTINUE account state; CONTINUE passes FTMO's account size / highest EOD balance / best day to the guard
    s = sub1(s, "    [ValidateSet('','ON','OFF')][string]$FloorStop='',", "    [ValidateSet('','ON','OFF')][string]$FloorStop='',\n    [ValidateSet('','NEW','CONTINUE')][string]$AccountState='',\n    [double]$FirmAccountSize=0,\n    [double]$FirmHighWater=0,\n    [double]$FirmBestDay=0,")
    s = sub1(s, "Write-Host 'Every run starts a NEW baseline from the current balance (owner 2026-11-03). On a prop account that is already down, the firm still measures its loss limits from the ORIGINAL balance, so the guard floor/buffer can sit below the firm floor.' -ForegroundColor Yellow\n",
             AF.firm_ps(FIRM_PS) + "$firm=Read-CalyxFirmState $AccountState $FirmAccountSize $FirmHighWater $FirmBestDay ([double]$probe.account.balance) ([bool]($ValidateOnly -or -not $Interactive)) $probe.history   # 2026-12-08 (A5); 2026-12-11 H2 history\n"
             "if($firm.Mode -eq 'NEW'){Write-Host 'Account state NEW: the guard measures the FTMO limits from the current balance. If this account has ALREADY traded, re-run and answer CONTINUE.' -ForegroundColor Yellow}\n")
    s = sub1(s, "    $inputs['FTMO1BestDayCapPercent']='4.5'\n",
             "    $inputs['FTMO1BestDayCapPercent']='4.5'\n"
             "    $inv=[Globalization.CultureInfo]::InvariantCulture;$inputs['FTMOInitialBalance']=([double]$firm.Size).ToString('G17',$inv);$inputs['FTMO1HighWaterSeed']=([double]$firm.HighWater).ToString('G17',$inv);$inputs['FTMO1BestDaySeed']=([double]$firm.BestDay).ToString('G17',$inv)   # 2026-12-08 (A5)\n")
    s = sub1(s, "Floor buffer: $FloorStop; reward withdrawals accepted (trailing floor re-based)`r`n", "Floor buffer: $FloorStop; reward withdrawals accepted (trailing floor re-based)`r`nAccount state: $($firm.Mode); firm size $($firm.Size); highest EOD balance $($firm.HighWater); best day $($firm.BestDay)`r`n")
    # 2026-11-25 owner: install with open trades too (the baseline uses the closed BALANCE; floating P&L is not part of it)
    s = sub1(s, "if([double]$probe.account.equity -lt [double]$probe.account.balance-0.005){throw 'Account must be flat (equity = balance) to start an FTMO 1-Step baseline.'}",
             "if([double]$probe.account.equity -lt [double]$probe.account.balance-0.005){Write-Host ('Floating loss on open trades: {0:N2}. The guard baseline uses the closed balance {1:N2}.' -f ([double]$probe.account.equity-[double]$probe.account.balance),[double]$probe.account.balance) -ForegroundColor Yellow}")
    # 2026-11-25 owner VPS: "Fatal Python error: Failed to import encodings module" -> the first python.exe on PATH was broken; pick a working one.
    s = sub1(s, "$python=(Get-Command python.exe -ErrorAction Stop).Source\n", FIND_PYTHON_PS + "$python=Find-CalyxPython\n")
    s = sub1(s, "foreach($symbol in $aliasMap.Keys){", "foreach($symbol in @($aliasMap.Keys | Where-Object { $_ -in @($selectedEntries | ForEach-Object { [string]$_.symbol }) })){")
    s = sub1(s, "$portfolio=@()\nforeach($entry in $manifest.entries){", "$portfolio=@()\nforeach($entry in $selectedEntries){")
    return s.replace('\n', '\r\n')


def cap_text(s):
    """2026-12-15 owner: "fix the 4.5x banner text". Since 2026-12-09 the guard's FTMOOpenRiskPercent=2.5 (total loss if every stop is hit <= 2.5% of
    the current balance) overrides FTMOTotalRiskMultiple, so the 4.5 / 6 / 8 / none question changed nothing: no longer asked, texts state the real cap."""
    for a, b in [("$TotalRiskCap=Read-CalyxTotalRiskCap $TotalRiskCap ([bool]$ValidateOnly)",
                  "$TotalRiskCap='4.5'   # 2026-12-15: not asked; the guard's 2.5% open-risk cap (FTMOOpenRiskPercent) overrides this multiple"),
                 ('Write-Host ("Open-risk caps: total "+$(if($TotalRiskCap -eq \'NONE\'){\'no cap\'}else{"$TotalRiskCap R"})+"; per symbol "',
                  'Write-Host ("Open-risk caps: total 2.5% of the current balance if every stop loss is hit (Gold Breakout buy + sell stop pair counted once); per symbol "'),
                 ("default 0.5% risk, 4.5x total, 3x per symbol)", "default 0.5% risk, total open risk <= 2.5% of the balance, 3x per symbol)"),
                 ("Write-Host \"Guard: total open risk $(Get-CalyxCapText $TotalRiskCap ($initial*$capPercent/100));",
                  "Write-Host \"Guard: total open risk <= 2.5% of the current balance if every stop loss is hit ($([math]::Round([double]$probe.account.balance*0.025,2)) now);"),
                 ("caps total $TotalRiskCap R / symbol", "caps total 2.5% of balance (all stops hit) / symbol")]:
        assert s.count(a) == 1, a; s = s.replace(a, b)
    assert '4.5x' not in s and 'Get-CalyxCapText $TotalRiskCap' not in s
    return s


def write_installers():
    root = HERE / '1-Step'; root.mkdir(exist_ok=True)
    (root / SCRIPT).write_bytes(cap_text(FR.installer(AF.installer(RP.guarded(installer())))).encode('utf-8'))
    h = sub1(read(F1S / 'Account-Helpers.ps1'), "throw 'FTMO 1-Step requires a hedging MT5 account", "throw 'Best 1-Step requires a hedging MT5 account")
    # 2026-11-25 owner: "make it apply no matter what is open or not". Open positions / pending orders are allowed: nothing is closed, they keep
    # their server-side SL/TP, the reinstalled EAs (same magics) manage them again, and the guard counts their original stop risk.
    h = sub1(h, "    if($Probe.positions -ne 0 -or $Probe.orders -ne 0){throw 'Account must be flat with no pending orders; nothing will be closed automatically.'}\n",
             "    if($Probe.positions -ne 0 -or $Probe.orders -ne 0){Write-Host (\"Open trades: {0} position(s), {1} pending order(s). They are NOT closed or changed; the EAs manage them again after the restart and the guard counts their stop risk. While a pending order exists the guard opens no NEW trades.\" -f $Probe.positions,$Probe.orders) -ForegroundColor Yellow}   # 2026-11-25: no longer requires a flat account\n")
    h = sub1(h, "foreach($field in @('login','server','currency','margin_mode','balance','equity')){", "foreach($field in @('login','server','currency','margin_mode','balance')){   # equity moves with open trades (2026-11-25)")
    (root / 'Account-Helpers.ps1').write_bytes(h.replace('\n', '\r\n').encode('utf-8')); write(root / 'probe_account.py', AF.probe(read(F1S / 'probe_account.py')))   # 2026-12-11 H2: + read-only deal-history summary
    print('installer + helpers written', flush=True)


def ng_risksupport():
    """2026-12-08 owner: "the system bat should risk 0.5% of the current balance always" (Exness $104k: Nasdaq 5M risked $75 = fixed $100 x the 0.75 Nasdaq factor).
    No-guard RiskSupport copy: the percentage budget and the strategy multiplier use the current BALANCE (was equity)."""
    t = read(BL.CURRENT / 'RiskSupport.mqh').replace('\r\n', '\n')
    t = sub1(t, ' double equity=AccountInfoDouble(ACCOUNT_EQUITY);\n double budget=',
             ' double equity=AccountInfoDouble(ACCOUNT_BALANCE);   // Best 1-Step no guard 2026-12-08: current balance (was equity)\n double budget=')
    t = sub1(t, ' double equity=AccountInfoDouble(ACCOUNT_EQUITY);\n return equity>0?',
             ' double equity=AccountInfoDouble(ACCOUNT_BALANCE);   // Best 1-Step no guard 2026-12-08: current balance (was equity)\n return equity>0?')
    write(NOGUARD / 'RiskSupport.mqh', t)


def build_uk_noguard(entries, compile_wrapper, flat):
    folder = NOGUARD / 'Sources' / 'b1'; folder.mkdir(parents=True, exist_ok=True); include = ftse_include(folder, False, True)
    write(folder / include, cno_text(read(folder / include))); name = 'Calyx Best1Step - uk100-monday-dip'
    exp = compile_wrapper('uk100-monday-dip', 'b1', flat.format(inc=include))   # 2026-12-27: use the returned path (Profile A names its wrappers 'Calyx ProfileA - ...')
    ng_risksupport()
    ukin = dict(FTSE_INPUTS, InpAdaptivePortfolioControls='false', InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0',
                InpPortfolioExpectedServer='', InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='')
    BL.write(NOGUARD / 'Sets' / 'uk100-monday-dip.set', '\n'.join(k + '=' + v for k, v in ukin.items()) + '\n')
    ukin['InpCalyxNoOpposite'] = 'false'; ukin['InpCalyxNewsBlock'] = 'false'; BL.write(NOGUARD / 'Sets' / 'uk100-monday-dip.set', '\n'.join(k + '=' + v for k, v in ukin.items()) + '\n')
    entries.append(dict(key='uk100-monday-dip', label=UK['label'], canonical='UK100', period=60, magic=int(ukin['InpMagic']), hourly=False, expert=exp,
                        settings='Sets/uk100-monday-dip.set', inputs=ukin, di_input=None, research_source=str(FTSE_SRC), research_sha256=BL.sha(FTSE_SRC)))


def build_noguard():
    """2026-11-17: every wrapper is recompiled from its package source with the Calyx No Opposite shim (InpCalyxNoOpposite, default false = the old
    order path). Inputs / sets = the Core 9 no-guard entries (minus its DI-ON Nasdaq) + the P4 no-guard Nasdaq (DI OFF) and Overnight Bias ORB, as before."""
    c9 = json.loads(read(CORE9_NG / 'Package.json')); p4 = json.loads(read(P4_NG / 'Package.json'))
    for pk in (CORE9_NG, P4_NG):
        for rel, digest in json.loads(read(pk / 'Checksums.json')).items(): assert BL.sha(pk / rel) == digest, ('package altered', pk.name, rel)
    assert BL.sha(CORE9_NG / 'RiskSupport.mqh') == BL.sha(P4_NG / 'RiskSupport.mqh')
    if NOGUARD.exists(): shutil.rmtree(NOGUARD)          # generated package only
    (NOGUARD / 'Experts').mkdir(parents=True); (NOGUARD / 'Sets').mkdir(); entries = []
    pick = [(CORE9_NG, e) for e in c9['entries'] if e['key'] != 'nasdaq-5m-candle-momentum' and e['key'] not in DROPPED] + [(P4_NG, e) for e in p4['entries'] if e['key'] in ('nasdaq-5m-candle-momentum', 'overnight-bias-orb')]
    cno_check(); caches = {}; ng_risksupport()   # the wrappers include ../../RiskSupport.mqh
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')

    def compile_wrapper(slug, family, text):
        folder = NOGUARD / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(CNO / n, folder / n)
        name = 'Calyx Best1Step - ' + slug; write(folder / (name + '.mq5'), cno_wrapper(text))
        closure = C9.expansion(folder, name + '.mq5')   # wrapper + strategy files (src_*), without the shim files
        assert '<Trade/Trade.mqh>' not in closure and '#include "CNO_Trade.mqh"' in closure and 'CNO_Tick();UR_StrategyTick();' in closure, slug
        assert not re.search(DIRECT_SEND, closure), slug   # every direct OrderSend of the strategy goes through the rule
        AF.sources(folder); CC.hook(BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NOGUARD / 'Experts' / (name + '.ex5')); return 'Experts/' + name + '.ex5'

    for root, e in pick:
        slug = e['key']
        if slug == 'nasdaq-5m-candle-momentum': assert 'InpCarryMode' in read(BL.CURRENT / 'Sources/src_7d5ce7953b20.mqh'), 'Nasdaq source must be the REPLACE build'
        if slug in NG_WRAP:
            family = NG_WRAP[slug]; src, prefix = NG_SRC[family]; folder = NOGUARD / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
            wrapper = src / (prefix + slug + '.mq5'); body = read(wrapper)
            for inc in re.findall(r'#include\s+"([^"]+)"', body):
                if not inc.startswith('../'): cno_copy(src / inc, folder, caches.setdefault(family, {}))
            expert = compile_wrapper(slug, family, body); source = str(wrapper)
        else:   # overnight-bias-orb: the P4 research source with its asserted edits
            folder = NOGUARD / 'Sources' / 'p4'; folder.mkdir(parents=True, exist_ok=True); inc = P4.flat_include(slug, folder, False, True)
            write(folder / inc, cno_text(read(folder / inc))); expert = compile_wrapper(slug, 'p4', flat.format(inc=inc)); source = 'P4 research source (P4/build.py flat_include)'
        inputs = dict(e['inputs'], InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        settext = read(root / e['settings']).rstrip('\r\n') + '\nInpCalyxNoOpposite=false\nInpCalyxNewsBlock=false\n'
        if slug == 'nasdaq-5m-candle-momentum': inputs.update(NAS_TRAIL); settext = set_override(settext, NAS_TRAIL)   # 2026-12-24 EMA120 trail from +0.5R
        BL.write(NOGUARD / e['settings'], settext)
        entries.append(dict(e, expert=expert, inputs=inputs, from_package=root.name, wrapper_source=source, tested_expert=e['expert'], tested_expert_sha256=BL.sha(root / e['expert'])))
    if 'asia-breakout' in SLUGS:   # 2026-12-11 C2: removed from the roster
        # 2026-11-18 Asia Breakout: AAA Final engine graph (risk multiplier -> RiskSupport) + the CNO shim, Edge 10 wrapper template
        folder = NOGUARD / 'Sources' / 'aaa'; folder.mkdir(parents=True, exist_ok=True); inc = aaa_graph(ASIA_SRC, folder, {})
        body = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#define OnTimer UR_StrategyTimer\n#include "' + inc + '"\n#undef OnInit\n#undef OnTick\n#undef OnTimer\n'
                'int OnInit(){if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}\n'
                'void OnTick(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}\n')
        exp = C9.expansion(folder, inc); assert 'return UR_RiskMultiplier();' in exp
        if re.search(r'void\s+OnTimer\s*\(', exp): body += 'void OnTimer(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTimer();}\n'
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(CNO / n, folder / n)
        asin = asia_inputs()
        if 'InpRiskMode' in asin: asin['InpRiskMode'] = '0'
        asin.update(InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='', InpPortfolioExpectedSymbol='',
                    InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        expert = compile_wrapper('asia-breakout', 'aaa', body)
        BL.write(NOGUARD / 'Sets' / 'asia-breakout.set', '\n'.join(k + '=' + v for k, v in asin.items()) + '\n')
        entries.append(dict(key='asia-breakout', label=ASIA['label'], canonical='XAUUSD', period=60, magic=int(asin['InpMagic']), hourly=False, expert=expert, settings='Sets/asia-breakout.set',
                            inputs=asin, di_input=None, production_source=str(ASIA_SRC), production_sha256=BL.sha(ASIA_SRC), production_ex5=str(ASIA_SRC.with_suffix('.ex5'))))
    # UK100 Monday dip: no-guard wrapper (RiskSupport sizing), the FTSE S2 inputs (2026-12-08: removed from the profile -> skipped)
    if 'uk100-monday-dip' in SLUGS: build_uk_noguard(entries, compile_wrapper, flat)
    # 2026-12-03 Gold Breakout QL A; folder.mkdir(parents=True, exist_ok=True); include = ftse_include(folder, False, True)
    # 2026-12-03 Gold Breakout QL A: v1.20 source, real buy stop (InpVirtualStop false = the tested order path), RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'gbql'; folder.mkdir(parents=True, exist_ok=True); gname = 'src_b1_gold-breakout-ql.mqh'; write(folder / gname, cno_text(gb_text(True)))
    gexp = compile_wrapper('gold-breakout-ql', 'gbql', flat.format(inc=gname))
    gbin = dict(gb_inputs(False), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'gold-breakout-ql.set', '\n'.join(k + '=' + v for k, v in gbin.items()) + '\n')
    entries.append(dict(key='gold-breakout-ql', label=GB['label'], canonical='XAUUSD', period=30, magic=int(gbin['InpMagic']), hourly=False, expert=gexp, settings='Sets/gold-breakout-ql.set',
                        inputs=gbin, di_input=None, research_source=str(GB_SRC), research_sha256=BL.sha(GB_SRC)))
    # 2026-12-04 Morning Momentum: research source with the asserted live edits, RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'mom'; folder.mkdir(parents=True, exist_ok=True); mname = 'src_b1_morning-momentum.mqh'; write(folder / mname, cno_text(mom_text(True)))
    mexp = compile_wrapper('morning-momentum', 'mom', flat.format(inc=mname))
    mmin = dict(mom_inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'morning-momentum.set', '\n'.join(k + '=' + v for k, v in mmin.items()) + '\n')
    entries.append(dict(key='morning-momentum', label=MOM['label'], canonical='USTEC', period=10, magic=int(mmin['InpMagic']), hourly=False, expert=mexp, settings='Sets/morning-momentum.set',
                        inputs=mmin, di_input=None, research_source=str(MOM_SRC), research_sha256=BL.sha(MOM_SRC)))
    # 2026-12-08 USDJPY Gotobi: research source with the asserted live edits, RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'gotobi'; folder.mkdir(parents=True, exist_ok=True); tname = 'src_b1_usdjpy-gotobi.mqh'; write(folder / tname, cno_text(gt_text(True)))
    shutil.copy2(GT_SRC.parent / 'GotobiDates.mqh', folder / 'GotobiDates.mqh')
    texp = compile_wrapper('usdjpy-gotobi', 'gotobi', flat.format(inc=tname))
    gtin = dict(gt_inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'usdjpy-gotobi.set', '\n'.join(k + '=' + v for k, v in gtin.items()) + '\n')
    entries.append(dict(key='usdjpy-gotobi', label=GT['label'], canonical='USDJPY', period=1, magic=int(gtin['InpMagic']), hourly=False, expert=texp, settings='Sets/usdjpy-gotobi.set',
                        inputs=gtin, di_input=None, research_source=str(GT_SRC), research_sha256=BL.sha(GT_SRC)))
    # 2026-12-08 Nasdaq Efficiency Breakout: research source with the asserted live edits, RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'neb'; folder.mkdir(parents=True, exist_ok=True); nname = 'src_b1_nasdaq-efficiency-breakout.mqh'; write(folder / nname, cno_text(neb_text(True)))
    nexp = compile_wrapper('nasdaq-efficiency-breakout', 'neb', flat.format(inc=nname))
    nbin = dict(neb_inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'nasdaq-efficiency-breakout.set', '\n'.join(k + '=' + v for k, v in nbin.items()) + '\n')
    entries.append(dict(key='nasdaq-efficiency-breakout', label=NEB['label'], canonical='USTEC', period=5, magic=int(nbin['InpMagic']), hourly=False, expert=nexp, settings='Sets/nasdaq-efficiency-breakout.set',
                        inputs=nbin, di_input=None, research_source=str(NEB_SRC), research_sha256=BL.sha(NEB_SRC)))
    # 2026-12-08 Relative Strength: research source with the asserted live edits, RiskSupport budget + CNO shim (2026-12-15: skipped, removed from the profile)
    if 'relative-strength' in SLUGS:
        folder = NOGUARD / 'Sources' / 'rs'; folder.mkdir(parents=True, exist_ok=True); rname = 'src_b1_relative-strength.mqh'; write(folder / rname, cno_text(rs_text(True)))
        rexp = compile_wrapper('relative-strength', 'rs', flat.format(inc=rname))
        rsin = dict(rs_inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                    InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        BL.write(NOGUARD / 'Sets' / 'relative-strength.set', '\n'.join(k + '=' + v for k, v in rsin.items()) + '\n')
        entries.append(dict(key='relative-strength', label=RS['label'], canonical='USTEC', period=1, magic=int(rsin['InpMagic']), hourly=False, expert=rexp, settings='Sets/relative-strength.set',
                            inputs=rsin, di_input=None, research_source=str(RS_SRC), research_sha256=BL.sha(RS_SRC)))
    # 2026-12-21 Gold Donchian Scalper (replaces 3 Way Gold): research source with the asserted live edits, RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'donchian'; folder.mkdir(parents=True, exist_ok=True); dname = 'src_b1_donchian-scalper.mqh'; write(folder / dname, cno_text(DC.text(True)))
    dexp = compile_wrapper(DC.SLUG, 'donchian', flat.format(inc=dname))
    dcin = dict(DC.inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'donchian-scalper.set', '\n'.join(k + '=' + v for k, v in dcin.items()) + '\n')
    entries.append(dict(key=DC.SLUG, label=DC.INFO['label'], canonical='XAUUSD', period=1, magic=int(dcin['InpMagic']), hourly=False, expert=dexp, settings='Sets/donchian-scalper.set',
                        inputs=dcin, di_input=None, research_source=str(DC.SRC), research_sha256=BL.sha(DC.SRC)))
    # 2026-12-26 Range Breakout Gold (replaces EMA3): live source, real stop orders, RiskSupport budget + CNO shim
    folder = NOGUARD / 'Sources' / 'rangebreak'; folder.mkdir(parents=True, exist_ok=True); rbname = 'src_b1_range-breakout-gold.mqh'; write(folder / rbname, cno_text(RB.text(True)))
    rbexp = compile_wrapper(RB.SLUG, 'rangebreak', flat.format(inc=rbname))
    rbin = dict(RB.inputs(True), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    BL.write(NOGUARD / 'Sets' / 'range-breakout-gold.set', '\n'.join(k + '=' + v for k, v in rbin.items()) + '\n')
    entries.append(dict(key=RB.SLUG, label=RB.INFO['label'], canonical='XAUUSD', period=5, magic=int(rbin['InpMagic']), hourly=False, expert=rbexp, settings='Sets/range-breakout-gold.set',
                        inputs=rbin, di_input=None, research_source=str(RB.SRC), research_sha256=BL.sha(RB.SRC)))
    # 2026-12-29 Gold NightFollow B (replaces XAU RSI VWAP + US100 Selective ORB V3): live source, market orders, RiskSupport budget + CNO shim
    if NF.SLUG in SLUGS:
        folder = NOGUARD / 'Sources' / 'nightfollow'; folder.mkdir(parents=True, exist_ok=True); nfname = 'src_b1_gold-nightfollow-b.mqh'; write(folder / nfname, cno_text(NF.text(True)))
        nfexp = compile_wrapper(NF.SLUG, 'nightfollow', flat.format(inc=nfname))
        nfin = dict(NF.inputs(True), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                    InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        BL.write(NOGUARD / 'Sets' / 'gold-nightfollow-b.set', '\n'.join(k + '=' + v for k, v in nfin.items()) + '\n')
        entries.append(dict(key=NF.SLUG, label=NF.INFO['label'], canonical='XAUUSD', period=1, magic=int(nfin['InpMagic']), hourly=False, expert=nfexp, settings='Sets/gold-nightfollow-b.set',
                            inputs=nfin, di_input=None, research_source=str(NF.SRC), research_sha256=BL.sha(NF.SRC)))
    # 2026-12-24 Nasdaq Noise Band (replaces US100 Selective ORB V3): research source with the asserted live edits, RiskSupport budget + CNO shim
    if NB.SLUG in SLUGS: folder = NOGUARD / 'Sources' / 'noiseband'; folder.mkdir(parents=True, exist_ok=True); nname = 'src_b1_noise-band-nasdaq.mqh'; write(folder / nname, cno_text(NB.text(True)))
    if NB.SLUG in SLUGS:
     nbexp = compile_wrapper(NB.SLUG, 'noiseband', flat.format(inc=nname))
     nbin = dict(NB.inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
     BL.write(NOGUARD / 'Sets' / 'noise-band-nasdaq.set', '\n'.join(k + '=' + v for k, v in nbin.items()) + '\n')
     entries.append(dict(key=NB.SLUG, label=NB.INFO['label'], canonical='USTEC', period=60, magic=int(nbin['InpMagic']), hourly=False, expert=nbexp, settings='Sets/noise-band-nasdaq.set',
                        inputs=nbin, di_input=None, research_source=str(NB.SRC), research_sha256=BL.sha(NB.SRC)))
    entries.sort(key=lambda e: SLUGS.index(e['key']))
    assert [e['key'] for e in entries] == SLUGS and len({e['magic'] for e in entries}) == len(SLUGS)
    assert next(e for e in entries if e['key'] == 'nasdaq-5m-candle-momentum')['inputs']['InpRequireDIAgreement'] == 'false'
    assert next(e for e in entries if e['key'] == 'usdjpy-london-open-momentum')['inputs']['InpRequireDIAgreement'] == 'true'
    for name in ('Installer-Helpers.ps1', 'Probe-MT5.py'): shutil.copy2(BL.CURRENT / name, NOGUARD / name)
    ng_risksupport()
    helpers = read(NOGUARD / 'Installer-Helpers.ps1'); wf = "Contains('path=Experts\\Calyx Weekend Flat\\')"
    assert helpers.count(wf) == 1, 'chart audit filter'
    BL.write(NOGUARD / 'Installer-Helpers.ps1', helpers.replace(wf, wf + " -or ([string](Get-Content -LiteralPath $_.FullName -Raw)).Contains('path=Experts\\Calyx News Guard\\')"))   # helper charts are not portfolio charts
    text = BL.read(BL.CURRENT / 'Install-Portfolio.ps1')
    for old, new, count in [('.Count -ne 17', f'.Count -ne {len(SLUGS)}', 3), ('return $ready -eq 17', f'return $ready -eq {len(SLUGS)}', 1), ('17-chart', f'{len(SLUGS)}-chart', 1), ("'CALYX - CURRENT14 + ORB05 PORTFOLIO'", "'CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)'", 1),
                            ('No FTMO restrictions, no shared $400/$450 daily stop. This is NOT the previously simulated guarded portfolio. Three-Way Gold risk applies to each module.',
                             'NO GUARD: no FTMO / prop limits, no shared daily stop, no adaptive governor. Risk is per trade per EA and stacks across open trades.', 1),
                            ("$answer=(Read-Host \"$label DI filter ON or OFF [ON]\").Trim().ToUpperInvariant(); if (-not $answer) { $answer='ON' }",
                             "$tested='ON'; $answer=(Read-Host \"$label DI filter ON or OFF (recommended $tested) [$tested]\").Trim().ToUpperInvariant(); if (-not $answer) { $answer=$tested }", 1),
                            ('DI OFF changes the tested preset. USDJPY ADX20 remains enabled.', 'Best 1-Step default: Nasdaq DI ON and USDJPY DI ON (ADX20 kept).', 1),
                            ("XAUUSD = @('XAUUSD', 'GOLD') }", "XAUUSD = @('XAUUSD', 'GOLD'); UK100 = @(" + ', '.join("'" + a + "'" for a in UK_ALIASES) + ") }", 1),
                            ("foreach ($canonical in @('USDJPY', 'USTEC', 'XAUUSD')) {", "foreach ($canonical in @('USDJPY', 'USTEC', 'XAUUSD', 'UK100')) {", 1),
                            ('CalyxCurrent14ORB05Setup', 'CalyxBest1StepSetup', None)]:
        found = text.count(old); assert found and (count is None or found == count), (old, found)
        text = text.replace(old, new)
    sel = (LIVE / 'Calyx-SelectEAs.ps1').read_text(encoding='utf-8').replace('\r\n', '\n').rstrip('\n')
    for old, new in [("    [ValidateSet('', 'ON', 'OFF')][string]$WeekendFlat = '',", "    [string[]]$SkipEAs = @(),\n    [ValidateSet('', 'ON', 'OFF')][string]$WeekendFlat = '',"),
                     ("function Read-CalyxNasdaqVersion", sel + "\n\nfunction Read-CalyxNasdaqVersion"),
                     ("    $WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat $false   # Calyx Weekend Flat (2026-11-11)\n",
                      "    $WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat $false   # Calyx Weekend Flat (2026-11-11)\n"
                      "    $package.entries=@(Select-CalyxEntries @($package.entries) $SkipEAs $false 'key' 'label' 'canonical')   # owner 2026-11-11: one by one\n"),
                     ("foreach ($canonical in @('USDJPY', 'USTEC', 'XAUUSD', 'UK100')) {", "foreach ($canonical in @(@('USDJPY', 'USTEC', 'XAUUSD', 'UK100') | Where-Object { $_ -in @($Package.entries | ForEach-Object { [string]$_.canonical }) })) {"),
                     (f"return $ready -eq {len(SLUGS)}", "return $ready -eq @($Items).Count"),
                     ("    [ValidateSet('', 'ON', 'OFF')][string]$WeekendFlat = '',\n", "    [ValidateSet('', 'ON', 'OFF')][string]$WeekendFlat = '',\n    [ValidateSet('', 'ON', 'OFF')][string]$NoOpposite = '',\n"),
                     ("function Read-CalyxNasdaqVersion", CNO_PS + "\nfunction Read-CalyxNasdaqVersion"),
                     ("    $WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat $false   # Calyx Weekend Flat (2026-11-11)\n",
                      "    $WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat $false   # Calyx Weekend Flat (2026-11-11)\n    $script:NoOpposite=Read-CalyxNoOpposite $NoOpposite $false   # Calyx No Opposite (2026-11-17)\n"),
                     ("    $inputs['InpPortfolioInstallNonce'] = [string]$InstallNonce\n",
                      "    $inputs['InpPortfolioInstallNonce'] = [string]$InstallNonce\n    $inputs['InpCalyxNoOpposite'] = if ($script:NoOpposite -eq 'ON') { 'true' } else { 'false' }   # Calyx No Opposite (2026-11-17)\n"
                      "    $inputs['InpCalyxNewsBlock'] = if ($script:NewsGuard -ne 'OFF') { 'true' } else { 'false' }   # Calyx News Guard (2026-11-18)\n"
                      "    if ($Item.Key -eq 'nasdaq-5m-candle-momentum') {   # 2026-11-18: Nasdaq 5M at a fraction of the chosen risk (tested 0.75)\n"
                      "        $inv = [Globalization.CultureInfo]::InvariantCulture\n"
                      "        if ($cash) { $inputs['InpPortfolioFixedUSD'] = ([double]::Parse($inputs['InpPortfolioFixedUSD'], $inv) * $NasdaqRiskFactor).ToString('G17', $inv) }\n"
                      "        else { $inputs['InpPortfolioPercent'] = ([double]::Parse($inputs['InpPortfolioPercent'], $inv) * $NasdaqRiskFactor).ToString('G17', $inv) }\n"
                      "    }\n"),
                     ("    [ValidateSet('', 'ON', 'OFF')][string]$NoOpposite = '',\n", "    [ValidateSet('', 'ON', 'OFF')][string]$NoOpposite = '',\n    [ValidateSet('', 'OFF', '2', '5')][string]$NewsGuard = '',\n    [double]$NasdaqRiskFactor = 1,\n"),   # owner 2026-12-08: no-guard Nasdaq 5M factor 1, not asked
                     ("function Read-CalyxNasdaqVersion", NASDAQ_FACTOR_PS + news_functions() + "\nfunction Read-CalyxNasdaqVersion"),
                     ("    $script:NoOpposite=Read-CalyxNoOpposite $NoOpposite $false   # Calyx No Opposite (2026-11-17)\n",
                      "    $script:NoOpposite=Read-CalyxNoOpposite $NoOpposite $false   # Calyx No Opposite (2026-11-17)\n"
                      "    $script:NewsGuard=Read-CalyxNewsGuard $NewsGuard $false '5'   # Calyx News Guard (2026-11-18): 5 min covers FTMO funded / The5ers (2) and FundingPips (5)\n"
                      "    $script:NasdaqRiskFactor=Read-CalyxNasdaqFactor $NasdaqRiskFactor $false   # asked; Enter = 0.75 (2026-11-19)\n"),
                     ("    Add-CalyxWeekendFlatChart $WeekendFlat (Join-Path $stage 'Charts') $dataRoot ([string]$portfolio[0].BrokerSymbol) $PackageRoot   # Calyx Weekend Flat (2026-11-11)\n",
                      "    Add-CalyxWeekendFlatChart $WeekendFlat (Join-Path $stage 'Charts') $dataRoot ([string]$portfolio[0].BrokerSymbol) $PackageRoot   # Calyx Weekend Flat (2026-11-11)\n"
                      "    Add-CalyxNewsGuardChart $script:NewsGuard (Join-Path $stage 'Charts') $dataRoot ([string]$portfolio[0].BrokerSymbol) $PackageRoot   # Calyx News Guard (2026-11-18)\n")]:
        assert text.count(old) == 1, (old[:60], text.count(old)); text = text.replace(old, new)
    # 2026-12-08 owner: always 0.5% of the current balance (no fixed-USD / percentage question)
    i = text.index("    if (-not $RiskMode) {\n        Write-Host 'CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)'"); j = text.index("    Assert-Risk $RiskMode $RiskValue\n", i)
    assert "Read-Host 'Risk mode [2]'" in text[i:j] and "'Percentage per trade [0.75]'" in text[i:j]
    text = text[:i] + ("    if (-not $RiskMode) { $script:RiskMode='PERCENT' }   # owner 2026-12-08: always a percentage of the current balance\n"
                       "    if ($RiskValue -eq 0) { $script:RiskValue=0.5 }   # owner 2026-12-08: 0.5% per trade on every EA\n"
                       "    Write-Host ('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD): risk {0} {1} of the CURRENT BALANCE per trade on every EA (Nasdaq 5M factor {2})' -f $RiskValue, $(if ($RiskMode -eq 'PERCENT') {'%'} else {'USD'}), $NasdaqRiskFactor) -ForegroundColor Green\n") + text[j:]
    text = RP.noguard(text)
    BL.write(NOGUARD / 'Install-Portfolio.ps1', text)
    BL.save(NOGUARD / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx BEST1STEP NOGUARD', entries=entries, orb_keys=[k for k in ['us100-selective-orb-v3'] if k in SLUGS], default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False,
                                           shared_daily_stop=False, adaptive_governor=False, selection='Owner 2026-11-11: Core 9 + P4 (Best 1-Step Search 2026-11-11, in-sample, selection-biased); Sell Nasdaq removed; UK100 Monday dip added (Best 1-Step UK100 Monday 2026-11-11). Owner 2026-11-17: Gold Band Wave and XAU Squeeze removed (last-year review, Multi Firm Funded 2026-11-17). Owner 2026-11-18: Asia Breakout added, Nasdaq 5M 0.75x risk, news guard (Best 1-Step Add Gold 2026-11-18). Owner 2026-12-03: Gold Breakout QL (version A) added (Best 1-Step Add Gold Breakout 2026-12-03). Owner 2026-12-04: Morning Momentum added (Best 1-Step Add Morning Momentum 2026-12-04). Owner 2026-12-08: USDJPY Gotobi added (Best 1-Step Add Gotobi 2026-12-08). Owner 2026-12-08: Nasdaq Efficiency Breakout (Viewer Nasdaq EXIT) added next to Nasdaq 5M (Best 1-Step Add Viewer Nasdaq 2026-12-08); UK100 Monday dip removed (Best 1-Step Final 13 2026-12-08). Owner 2026-12-08: Relative Strength added (F14); removed 2026-12-15. Owner 2026-12-21: 3 Way Gold replaced by the Gold Donchian Scalper (Best 1-Step Add Donchian 2026-12-21). Owner 2026-12-26: Range Breakout Gold replaces EMA3. Owner 2026-12-29: XAU RSI VWAP + US100 Selective ORB V3 removed, Gold NightFollow B added (Profiles Swap NightFollow 2026-12-29).', compatibility=c9['compatibility'],
                                           no_live_installation=True, sources=dict(core9=c9['version'], p4=p4['version'])))
    paths = [NOGUARD / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py')] + sorted((NOGUARD / 'Experts').glob('*.ex5')) + sorted((NOGUARD / 'Sets').glob('*.set'))
    BL.save(NOGUARD / 'Checksums.json', {str(p.relative_to(NOGUARD)).replace(chr(92), '/'): BL.sha(p) for p in paths}); print('Built no guard,', len(entries), 'EAs (all wrappers recompiled with the Calyx No Opposite shim)', flush=True)


def main():
    anyb = json.loads(read(ANY / 'PACKAGE.json')); edge = json.loads(read(EDGE / 'Package.json'))
    for name, digest in anyb['files'].items(): assert sha(ANY / 'package' / name) == digest, ('package altered', name)
    sources = (ANY, F1S, EDGE, BL.CURRENT, CORE9_NG, P4_NG, LIVE / 'Core 9', LIVE / 'P4', P4.VIDEO_SRC.parent, P4.GBW_SRC.parent, FTSE_SRC.parent, GB_SRC.parent, MOM_SRC.parent, GT_SRC.parent, NEB_SRC.parent, RS_SRC.parent, DC.SRC.parent, NB.SRC.parent, RB.SRC.parent, NF.SRC.parent)
    before = {str(p): sha(p) for src in sources for p in src.rglob('*') if p.is_file()}
    build_noguard(); build_guarded(anyb, edge); write_installers()
    assert {str(p): sha(p) for src in sources for p in src.rglob('*') if p.is_file()} == before, 'source packages must stay unchanged'
    print('DONE', VERSION, 'no MT5 terminal touched', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['installer']: write_installers()
    elif sys.argv[1:] == ['noguard']:   # 2026-12-08: no-guard package only (guarded package untouched)
        build_noguard()
    elif sys.argv[1:] == ['guarded']:   # 2026-11-25: guarded package + installers only; the no-guard package is not rebuilt
        anyb = json.loads(read(ANY / 'PACKAGE.json')); edge = json.loads(read(EDGE / 'Package.json')); build_guarded(anyb, edge); write_installers()
    else: main()
