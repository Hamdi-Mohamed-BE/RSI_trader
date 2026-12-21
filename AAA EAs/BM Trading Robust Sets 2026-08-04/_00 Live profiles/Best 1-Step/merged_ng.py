"""2026-12-21 owner: "let's add Merged as build" + "do it and push it to github" -> Best 1-Step NO GUARD (Exness); then "update it too as we agreed" -> the guarded FTMO build too: XAU RSI VWAP removed, USDJPY range merged EA
(G7 slot "USDJPY Breakout NYC" + G8 slot "USDJPY Breakout Daily", each slot InpSlotRiskFactor 0.5 = the EA risks one EA's worth when both trade) added.
Evidence: USDJPY Range Breakouts Raw 2026-12-20/PARITY_MERGED.json (merged = separate EAs) and Best 1-Step USDJPY Merged 2026-12-20/ (profile MRSING vs CURNG).
Guarded (2026-12-21, owner decision; the guarded FTMO sims were worse: MRSI pass <=180 d 83.4% vs 88.7%, lost 9.8% vs 7.8%): real buy / sell stops through EVERY guard check
(FTMOAllowStopOrders, checks ON), FTMOEntryRiskFactor 0.5 = each slot half the per-entry cap, new guard input FTMOStopOrderMagicSpan 2 = the guard deletes both slots'
pending stops at a loss latch / the daily reserve / the best-day cap (default 1 = old behaviour on every other chart).
Asserted live edits; the tester path is unchanged (parity checked natively):
 (1) live clock = broker clock (TimeTradeServer - TimeGMT) instead of the fixed UTC-offset input (tester keeps the input);
 (2) restart-safe: if the EA restarts with its own position / pending orders, the placement time is rebuilt from the order setup time, so the 11:00 NY / 21:00 Bucharest
     exit still happens; a slot never places twice in the same placement bar (order history check);
 (3) RiskSupport budget (installer risk % of the current balance) x InpSlotRiskFactor; below the broker minimum lot it trades the minimum lot (no guard rule 2026-12-08);
 (4) unused InpAdaptivePortfolioControls for the installer preset checks."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / 'USDJPY Range Breakouts Raw 2026-12-20/EA/USDJPY Range Merged.mq5'
SLUG = 'usdjpy-range-merged'
INFO = dict(label='USDJPY Range Breakout (NYC + Daily)', symbol='USDJPY', timeframe='M1', period=1)


def sub1(t, old, new):
    assert t.count(old) == 1, ('merged_ng anchor', old[:70], t.count(old)); return t.replace(old, new)


def text(noguard=True):
    t = Path(SRC).read_text(encoding='utf-8').replace('\r\n', '\n')
    t = sub1(t, 'input long   InpMagic = 26122007;\n',
             'input long   InpMagic = 26122007;\ninput bool   InpAdaptivePortfolioControls = false;   // Best 1-Step build: unused, kept for the installer preset checks\n')
    t = sub1(t, 'datetime ToClock(const int clock, const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + ClockOffset(clock, utc) * 3600; }',
             'int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours * 3600; datetime s = TimeTradeServer(), u = TimeGMT(); if(s <= 0 || u <= 0) return InpServerUtcOffsetHours * 3600; return (int)MathRound((double)(s - u) / 1800.0) * 1800; }   // Best 1-Step build: live = broker clock\n'
             'datetime ToClock(const int clock, const datetime server) { datetime utc = server - SrvOffSec(); return utc + ClockOffset(clock, utc) * 3600; }')
    if noguard:
     t = sub1(t, '   double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent * InpSlotRiskFactor / 100.0 / MathAbs(one);\n',
             '   double money = UR_RiskBudget() * InpSlotRiskFactor;   // Best 1-Step no guard: installer budget x slot factor\n   if(money <= 0.0) return 0.0;\n   double raw = money / MathAbs(one);\n')
     t = sub1(t, '   return (v < mn ? 0.0 : v);\n',
             '   if(v < mn - 1e-12) { PrintFormat("USDJPY Range: budget %.2f fits %.4f lots < broker minimum %.2f; trading the minimum lot (risk %.2f)", money, raw, mn, MathAbs(one) * mn); v = mn; }   // no guard: always trade\n   return v;\n')
    # restart safety
    t = sub1(t, 'void Init(Slot &s,',
             'datetime SetupBar(const Slot &s, const datetime setup) { int sh = iBarShift(_Symbol, s.tf, setup, false); return (sh < 0 ? setup : iTime(_Symbol, s.tf, sh)); }\n'
             'void Recover(Slot &s, const bool has, const ulong pt)   // Best 1-Step build: rebuild the placement time after an EA / terminal restart\n'
             '  {\n'
             '   if(s.placed > 0) return;\n'
             '   datetime setup = 0;\n'
             '   for(int i = OrdersTotal() - 1; i >= 0; i--) { ulong t = OrderGetTicket(i); if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == s.magic) { datetime x = (datetime)OrderGetInteger(ORDER_TIME_SETUP); if(setup == 0 || x < setup) setup = x; } }\n'
             '   if(setup == 0 && has && PositionSelectByTicket(pt)) { ulong id = (ulong)PositionGetInteger(POSITION_IDENTIFIER); if(HistoryOrderSelect(id)) setup = (datetime)HistoryOrderGetInteger(id, ORDER_TIME_SETUP); if(setup == 0) setup = (datetime)PositionGetInteger(POSITION_TIME); }\n'
             '   if(setup == 0) return;\n'
             '   s.placed = SetupBar(s, setup); if(has) s.seen = pt;\n'
             '   PrintFormat("USDJPY Range %s: restart - placement time rebuilt %s, exit %s", s.tag, TimeToString(s.placed), TimeToString(s.placed + s.hold * 60));\n'
             '  }\n'
             'bool PlacedInBar(const Slot &s, const datetime b0)   // Best 1-Step build: never place twice in the same placement bar (restart inside the bar)\n'
             '  {\n'
             '   if(!HistorySelect(b0, TimeCurrent() + 60)) return true;\n'
             '   for(int i = HistoryOrdersTotal() - 1; i >= 0; i--) { ulong o = HistoryOrderGetTicket(i); if(o > 0 && HistoryOrderGetInteger(o, ORDER_MAGIC) == s.magic && HistoryOrderGetString(o, ORDER_SYMBOL) == _Symbol && (datetime)HistoryOrderGetInteger(o, ORDER_TIME_SETUP) >= b0) return true; }\n'
             '   return false;\n'
             '  }\n\n'
             'void Init(Slot &s,')
    t = sub1(t, '   ulong pt; bool has = OwnPosition(s.magic, pt);\n',
             '   ulong pt = 0; bool has = OwnPosition(s.magic, pt);\n   if(s.placed == 0 && (has || OwnPendings(s.magic) > 0) && !(bool)MQLInfoInteger(MQL_TESTER)) Recover(s, has, pt);   // Best 1-Step build\n')
    t = sub1(t, '   if(s.oneDay && s.tradeDay == cd) return;\n',
             '   if(s.oneDay && s.tradeDay == cd) return;\n   if(!(bool)MQLInfoInteger(MQL_TESTER) && PlacedInBar(s, b0)) return;   // Best 1-Step build: restart-safe\n')
    if not noguard:   # guarded: CTrade and direct sends go through the FTMO 1-Step guard; the request (InpRiskPercent = 1.5x the chosen risk) is cut to the slot cap
        t = sub1(t, '#include <Trade/Trade.mqh>', '#include "FTMO_Trade.mqh"'); t = re.sub(r'\bOrderSend\(', 'FTMOOrderSend(', t)
    t = sub1(t, '// Calyx research: G7 + G8 USDJPY range breakouts merged into ONE EA (owner 2026-12-20). RESEARCH ONLY - never attach to a live chart.\n',
             '// Calyx Best 1-Step ' + ('NO GUARD' if noguard else 'FTMO 1-Step GUARDED') + ' build of the merged USDJPY range EA (owner 2026-12-21); generated by _00 Live profiles/Best 1-Step/merged_ng.py from the research source.\n')
    return t


def inputs():
    v = {m[1]: m[2].strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(\w+)\s*=\s*([^;]+);', text(True), re.M)}
    assert v['InpRiskPercent'] == '0.5' and v['InpSlotRiskFactor'] == '0.5' and v['InpEnableG7'] == 'true' and v['InpEnableG8'] == 'true' and v['InpMagic'] == '26122007'
    v['InpServerUtcOffsetHours'] = '0'; return {k: v[k] for k in ('InpRiskPercent', 'InpSlotRiskFactor', 'InpEnableG7', 'InpEnableG8', 'InpServerUtcOffsetHours', 'InpMagic', 'InpAdaptivePortfolioControls')}


def guard_patch(g):
    """FTMOStopOrderMagicSpan: the stop-order chart owns magics FTMOStopOrderMagic .. +span-1 (default 1 = old behaviour)."""
    g = sub1(g, 'input bool   FTMOStopOrdersNoChecks=false;',
             'input int    FTMOStopOrderMagicSpan=1;   // 2026-12-21: stop orders of magics FTMOStopOrderMagic .. +span-1 belong to this chart (2 = USDJPY range merged EA: NYC + Daily slots)\ninput bool   FTMOStopOrdersNoChecks=false;')
    g = sub1(g, 'datetime ftmo_stop_del_try=0;\n', 'bool FTMOOwnStopMagic(const long m){return m>=FTMOStopOrderMagic && m<FTMOStopOrderMagic+MathMax(1,FTMOStopOrderMagicSpan);}   // 2026-12-21\ndatetime ftmo_stop_del_try=0;\n')
    g = sub1(g, "if(OrderGetString(ORDER_SYMBOL)!=_Symbol || OrderGetInteger(ORDER_MAGIC)!=FTMOStopOrderMagic)continue;", "if(OrderGetString(ORDER_SYMBOL)!=_Symbol || !FTMOOwnStopMagic(OrderGetInteger(ORDER_MAGIC)))continue;")
    g = sub1(g, "if(o>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==FTMOStopOrderMagic)own=true;", "if(o>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && FTMOOwnStopMagic(OrderGetInteger(ORDER_MAGIC)))own=true;")
    return g


def installer_patch(t):
    """Guarded installer: the merged chart's per-entry cap is half the chosen risk (each slot), also in the risk preview."""
    old = "$inputs['FTMOEntryRiskFactor']=if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){$NasdaqRiskFactor.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)}else{'1.0'}"
    t = sub1(t, old, "$inputs['FTMOEntryRiskFactor']=if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){$NasdaqRiskFactor.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)}elseif([string]$entry.slug -eq '" + SLUG + "'){'0.5'}else{'1.0'}")
    old = "Factor=$(if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){[double]$NasdaqRiskFactor}else{1.0})"
    if old in t: t = sub1(t, old, "Factor=$(if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){[double]$NasdaqRiskFactor}elseif([string]$entry.slug -eq '" + SLUG + "'){0.5}else{1.0})")
    return t
