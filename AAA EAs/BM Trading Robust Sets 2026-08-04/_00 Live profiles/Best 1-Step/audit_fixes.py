"""CoTrader audit fixes (audit of 2026-12-09, Annex A; owner 2026-12-11: "do his changes as he says" + "finish everything in one go").
Loaded by build.py. Every patch is an asserted string replacement (fails the build if the anchor is missing) and is idempotent.

  guard(g)            H1 daily anchor from deal history, H3 non-trade deals, H4 closes never blocked, H5 per-EA waits + lock retry,
                      H6 alert when entries are blocked, H7 latch alerts + automatic UNCERTAIN resolution
  sources(folder)     H9 3 Way Gold restart state, H10 XAU RSI VWAP UTC day + spread cap, H12 rounded live server offset (AAA engine copies)
  installer(s)        H2 refuse NEW on a traded account / CONTINUE defaults rebuilt from history, H8 Relative Strength skipped in the challenge + roster print
  probe(p)            read-only deal-history summary for H2
"""
import re
from pathlib import Path

MARK = 'CoTrader audit 2026-12-11'


def sub1(text, old, new, count=1):
    n = text.count(old)
    assert n == count, ('audit_fixes anchor', n, old[:120])
    return text.replace(old, new)


# ------------------------------------------------------------------------------------------------ guard
GUARD_HELPERS = r'''
// ---- CoTrader audit 2026-12-11 (H3 / H6 / H7): alerts. Print + terminal Alert + MT5 push (push only if set up in Tools > Options > Notifications).
input string FTMORewardComment="";   // H3 2026-12-11: optional text a reward withdrawal's deal comment must contain ("" = any negative balance deal that leaves the balance >= the account size, funded phase only)
uint FTMOHash(const string s){uint h=2166136261;for(int i=0;i<StringLen(s);i++)h=(h^(uint)StringGetCharacter(s,i))*16777619;return h;}
void FTMOAlertOnce(const string id,const string msg) {
   string k=FTMOKey("AL_"+id);if(GlobalVariableCheck(k))return;
   GlobalVariableSet(k,(double)TimeLocal());
   string m="Calyx guard "+IntegerToString(FTMOExpectedLogin)+" "+_Symbol+": "+msg;Print(m);
   if(!MQLInfoInteger(MQL_TESTER)){Alert(m);SendNotification(StringSubstr(m,0,255));}
}
void FTMOLatch(const string key,const string why) {   // H7: every latch raises an alert once
   if(GlobalVariableCheck(key))return;
   GlobalVariableSet(key,1);FTMOAlertOnce(StringFormat("LT%08X",FTMOHash(key)),"LATCH SET ("+why+"): NEW entries stopped; open trades keep their stops and are still managed.");
}
bool FTMOBlockWorthAlert(const string why) {   // H6: routine, self-clearing reasons are not pushed
   string quiet[]={"wait","busy","stale quote","already passed","news window","no-opposite","cooldown","unsupported","missing/invalid SL","risk rounding"};
   for(int i=0;i<ArraySize(quiet);i++)if(StringFind(why,quiet[i])>=0)return false;
   return true;
}
void FTMOUnlock(const int h){if(h!=INVALID_HANDLE)FileClose(h);}
'''


HWM_OLD = '   return MathMax(MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed),GlobalVariableCheck(k)?GlobalVariableGet(k):0.0);}'
HWM_NEW = '   return GlobalVariableCheck(k)?GlobalVariableGet(k):MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);}   // H3 2026-12-14: the ledger value (re-based after a reward) wins; it already starts at max(install balance, seed)'


CURBAL = [   # owner 2026-12-14: "always risk based on the current balance" (guarded too). FTMO firm limits stay % of the account size.
    ('double FTMORiskCap(){return FTMOReferenceBalance*FTMORiskCapPercent/100.0*MathMax(0.05,MathMin(1.0,FTMOEntryRiskFactor));}',
     'double FTMORiskBase(){double b=AccountInfoDouble(ACCOUNT_BALANCE);return MathIsValidNumber(b)&&b>0?b:FTMOReferenceBalance;}   // owner 2026-12-14: risk = % of the CURRENT balance\n'
     'double FTMORiskCap(){return FTMORiskBase()*FTMORiskCapPercent/100.0*MathMax(0.05,MathMin(1.0,FTMOEntryRiskFactor));}'),
    ('double FTMOTotalRiskCap(){if(FTMOOpenRiskPercent>0)return FTMOReferenceBalance*FTMOOpenRiskPercent/100.0;return FTMOTotalRiskMultiple<=0?DBL_MAX:FTMOReferenceBalance*FTMORiskCapPercent*(FTMOTotalRiskMultiple/100.0);}',
     'double FTMOTotalRiskCap(){if(FTMOOpenRiskPercent>0)return FTMORiskBase()*FTMOOpenRiskPercent/100.0;return FTMOTotalRiskMultiple<=0?DBL_MAX:FTMORiskBase()*FTMORiskCapPercent*(FTMOTotalRiskMultiple/100.0);}'),
    ('double FTMOSymbolRiskCap(){return FTMOSymbolRiskMultiple<=0?DBL_MAX:FTMOReferenceBalance*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}',
     'double FTMOSymbolRiskCap(){return FTMOSymbolRiskMultiple<=0?DBL_MAX:FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}'),
    ('AccountInfoDouble(ACCOUNT_EQUITY)*FTMOAllocationValue/100.0;', 'AccountInfoDouble(ACCOUNT_BALANCE)*FTMOAllocationValue/100.0;   // owner 2026-12-14: balance, not equity'),
]


def guard(g):
    if MARK in g: return g
    g = sub1(g, 'bool FTMOAccountOK() {', GUARD_HELPERS + 'bool FTMOAccountOK() {')
    g = sub1(g, HWM_OLD, HWM_NEW)   # H3 2026-12-14 (found by the tester harness)
    for o, n in CURBAL: g = sub1(g, o, n)   # owner 2026-12-14: current-balance risk
    g = sub1(g, '#define CALYX_PROP_READY_GUARD\n', '#define CALYX_PROP_READY_GUARD\n// ' + MARK + ': H1 H3 H4 H5 H6 H7 applied by Best 1-Step/audit_fixes.py\n')
    # H7: the breach latch belongs to this install (a reinstall = new start time = new key), not to the login forever
    g = g.replace('FTMOKey("BREACHED")', 'FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime))')
    # H1: the daily anchor is always the last Prague-midnight balance rebuilt from deal history (was the install balance on the install day)
    g = sub1(g, '   bool install_day=today==start_day;\n', '')
    g = sub1(g, '         if(!install_day && is_today)delta+=net;\n',
             '         // H1 2026-12-11: balance deals before the install (e.g. the account funding) are not trading P&L: not part of today\'s delta\n')
    g = sub1(g, '   anchor=install_day?FTMOReferenceBalance:AccountInfoDouble(ACCOUNT_BALANCE)-delta;',
             '   anchor=AccountInfoDouble(ACCOUNT_BALANCE)-delta;   // H1 2026-12-11: balance now minus today\'s trading P&L = the Prague-midnight balance, also on the install day')
    # H3: only a recognised reward withdrawal (funded phase, leaves the balance >= the account size, optional comment) re-bases the floor; anything else alerts
    g = sub1(g, '            if(!(FTMOAcceptWithdrawals && type==DEAL_TYPE_BALANCE && net<0))return false;\n',
             '            bool reward=FTMOAcceptWithdrawals && FTMOPhase==3 && type==DEAL_TYPE_BALANCE && net<0 && FTMOReferenceBalance+cum+net>=FTMOInitial()-0.01 &&\n'
             '                        (StringLen(FTMORewardComment)==0 || StringFind(HistoryDealGetString(d,DEAL_COMMENT),FTMORewardComment)>=0);\n'
             '            if(!reward){FTMOAlertOnce("FD"+IntegerToString((long)d),StringFormat("non-trade deal #%I64u %.2f (type %d, comment \'%s\') after the install is not a recognised reward withdrawal: NEW entries stopped. Check it, then reinstall with CONTINUE.",d,net,type,HistoryDealGetString(d,DEAL_COMMENT)));return false;}   // H3 2026-12-11\n')
    # H6: blocked entries raise an alert (once per reason per Prague day)
    g = sub1(g, '   FTMONote(why);return false;\n}',
             '   FTMONote(why);\n'
             '   if(!ftmo_dry && FTMOBlockWorthAlert(why))FTMOAlertOnce(StringFormat("B%d_%08X",FTMODay(TimeGMT()),FTMOHash(why)),"entries blocked: "+why);   // H6 2026-12-11\n'
             '   return false;\n}')
    # H7: latches through FTMOLatch (alert)
    g = sub1(g, '   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())GlobalVariableSet(breach,1);\n   if(equity<=anchor-FTMODailyReserve())GlobalVariableSet(daystop,1);\n',
             '   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(breach,"FTMO floor or daily hard loss touched");\n   if(equity<=anchor-FTMODailyReserve())FTMOLatch(daystop,"daily loss reserve reached");\n')
    g = sub1(g, '   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())GlobalVariableSet(FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime)),1);\n   if(equity<=anchor-FTMODailyReserve())GlobalVariableSet(FTMOKey("STOP_"+IntegerToString(day)),1);\n',
             '   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime)),"FTMO floor or daily hard loss touched");\n   if(equity<=anchor-FTMODailyReserve())FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"daily loss reserve reached");\n'
             + UNCERTAIN_RESOLVE)
    g = sub1(g, '         GlobalVariableSet(FTMOKey("UNCERTAIN"),1);\n',
             '         GlobalVariableSet(FTMOKey("UNCERTAIN_AT"),(double)TimeLocal());GlobalVariableSet(FTMOKey("UNCERTAIN_MAGIC"),(double)r.magic);\n'
             '         FTMOLatch(FTMOKey("UNCERTAIN"),"uncertain execution on "+r.symbol+"; resolved automatically from positions / history after 30 s");   // H7 2026-12-11\n')
    # H4: closes, SL moves and removals: no account check, no lock requirement, no request budget, short cooldown; strategy management always runs
    g = sub1(g, '   if(!FTMOAccountOK())return FTMOReject(result,"account/server/currency/symbol lock");\n   MqlTradeRequest r=request;\n', '   MqlTradeRequest r=request;\n')
    g = sub1(g, '   bool entry=!closing && !protection && !removing;\n',
             '   bool entry=!closing && !protection && !removing;\n'
             '   if(entry && !FTMOAccountOK())return FTMOReject(result,"account/server/currency/symbol lock");   // H4 2026-12-11: closes / SL moves / removals are never blocked by the account check\n')
    g = sub1(g, '   int lock=FileOpen(FTMOIdentity()+".lock",FILE_READ|FILE_WRITE|FILE_BIN|FILE_COMMON);\n   if(lock==INVALID_HANDLE)return FTMOReject(result,"portfolio busy");\n',
             '   // H4 / H5 2026-12-11: retry the shared lock (entries up to 12 s, management 1.5 s); management goes ahead without it\n'
             '   int lock=INVALID_HANDLE;uint lock_t0=GetTickCount();\n'
             '   for(int lt=(entry?480:60);;lt--){lock=FileOpen(FTMOIdentity()+".lock",FILE_READ|FILE_WRITE|FILE_BIN|FILE_COMMON);if(lock!=INVALID_HANDLE || lt<=0)break;Sleep(25);}   // 2026-12-14: counted tries (12 s / 1.5 s), same in the tester and live\n'
             '   if(lock==INVALID_HANDLE && entry)return FTMOReject(result,"portfolio busy");\n'
             '   if(entry && !FTMOFreeStop(r)){string ew0=FTMOKey("ENTRY_WAIT");for(int wt=120;wt>0 && GlobalVariableCheck(ew0) && TimeLocal()<GlobalVariableGet(ew0);wt--)Sleep(100);}   // H5: wait out the 3 s reconciliation instead of dropping the entry\n')
    n = g.count('FileClose(lock)'); assert n >= 6, n
    g = g.replace('FileClose(lock)', 'FTMOUnlock(lock)')
    g = sub1(g, '   if(requests>=1900 || (entry && requests>=1400) || (protection && requests>=1700)){',
             '   if((entry && requests>=1400) || (protection && requests>=1700)){   // H4 2026-12-11: closes / removals never refused for the request budget\n   ')
    g = sub1(g, '   if(!entry)GlobalVariableSet(retry,(double)(TimeLocal()+(filled?2:result.retcode==TRADE_RETCODE_MARKET_CLOSED?900:60)));',
             '   if(!entry)GlobalVariableSet(retry,(double)(TimeLocal()+(filled?2:result.retcode==TRADE_RETCODE_MARKET_CLOSED?((closing||removing)?60:900):((closing||removing)?1:5))));   // H4 2026-12-11: was 60 s (900 s market closed) for every failure')
    g = sub1(g, 'bool FTMOPulse() {\n   if(!FTMOAccountOK())return false;',
             'bool FTMOPulse() {\n   if(!FTMOAccountOK())return true;   // H4 2026-12-11: trailing / break-even / time exits always run; entries are still refused in FTMOOrderSend')
    # H5: a failed entry waits 5 s for THAT EA only (was 60 s for the whole account); re-send a requote / price change within 10% of the stop distance
    g = sub1(g, '      GlobalVariableSet(FTMOKey("ENTRY_WAIT"),(double)(TimeLocal()+60));\n',
             '      GlobalVariableSet(FTMOKey("EW_"+IntegerToString((long)r.magic)),(double)(TimeLocal()+5));GlobalVariableSet(FTMOKey("ENTRY_WAIT"),(double)TimeLocal());   // H5 2026-12-11: per EA, 5 s\n')
    g = sub1(g, '   if(!ftmo_dry)GlobalVariableSet(last,(double)(TimeLocal()+3));\n',
             '   string ewk=FTMOKey("EW_"+IntegerToString((long)r.magic));\n'
             '   if(!ftmo_dry && GlobalVariableCheck(ewk) && TimeLocal()<GlobalVariableGet(ewk))return FTMOReject(result,"entry retry wait (this EA)");   // H5 2026-12-11\n'
             '   if(!ftmo_dry)GlobalVariableSet(last,(double)(TimeLocal()+3));\n')
    g = sub1(g, '   bool sent=OrderSend(r,result);\n',
             '   bool sent=OrderSend(r,result);\n'
             '   if(entry && r.action==TRADE_ACTION_DEAL) {   // H5 2026-12-11: requote / price change: re-send up to 3 times within 10% of the stop distance\n'
             '      double p0=r.price,band=0.10*MathAbs(r.price-r.sl);\n'
             '      for(int a=0;a<3 && (result.retcode==TRADE_RETCODE_REQUOTE || result.retcode==TRADE_RETCODE_PRICE_CHANGED || result.retcode==TRADE_RETCODE_PRICE_OFF);a++) {\n'
             '         Sleep(200);MqlTick t2={};if(!SymbolInfoTick(r.symbol,t2))break;\n'
             '         double p2=FTMOMarketType(r.type)==ORDER_TYPE_BUY?t2.ask:t2.bid;if(MathAbs(p2-p0)>band)break;\n'
             '         r.price=p2;ZeroMemory(result);sent=OrderSend(r,result);\n'
             '      }\n'
             '   }\n')
    return g


UNCERTAIN_RESOLVE = r'''   // H7 2026-12-11: an UNCERTAIN execution is resolved from positions / orders / history after 30 s with the terminal connected.
   // Whatever happened, the result is now visible: a filled position or a placed order is counted as open risk at its stop.
   if(GlobalVariableCheck(FTMOKey("UNCERTAIN")) && TerminalInfoInteger(TERMINAL_CONNECTED)) {
      if(!GlobalVariableCheck(FTMOKey("UNCERTAIN_AT")))GlobalVariableSet(FTMOKey("UNCERTAIN_AT"),(double)TimeLocal());
      if(TimeLocal()-GlobalVariableGet(FTMOKey("UNCERTAIN_AT"))>=30) {
         long um=GlobalVariableCheck(FTMOKey("UNCERTAIN_MAGIC"))?(long)GlobalVariableGet(FTMOKey("UNCERTAIN_MAGIC")):0;int found=0;
         for(int i=0;i<PositionsTotal();i++)if(PositionGetTicket(i)>0 && PositionGetInteger(POSITION_MAGIC)==um)found++;
         for(int k=0;k<OrdersTotal();k++)if(OrderGetTicket(k)>0 && OrderGetInteger(ORDER_MAGIC)==um)found++;
         GlobalVariableDel(FTMOKey("UNCERTAIN"));GlobalVariableDel(FTMOKey("UNCERTAIN_AT"));
         FTMOAlertOnce(StringFormat("UR%d",(int)(TimeLocal()%100000000)),StringFormat("uncertain execution resolved: %d open position(s)/order(s) of magic %I64d found and counted at their stops; NEW entries allowed again.",found,um));
      }
   }
'''


# ------------------------------------------------------------------------------------------------ strategy sources
OFFSET_OLD = 'return (int)(server-TimeGMT());'
OFFSET_NEW = 'return (int)MathRound((server-TimeGMT())/900.0)*900;   // H12 CoTrader audit 2026-12-11: rounded live offset (a 1 s jitter shifted the session)'

TWG_OLD = ' S[s].trailDist=MathAbs(initial[k].fill-initial[k].sl);S[s].best=initial[k].fill;S[s].posId=id;S[s].partialDone=false;S[s].pendSL=0;'
TWG_NEW = (' // H9 CoTrader audit 2026-12-11: after a restart rebuild the INITIAL stop from the entry order and the partial flag from the deal history\n'
           ' bool hadOut=false;double osl=0,ovol=0;\n'
           ' if(HistorySelectByPosition(id)){for(int j=0;j<HistoryDealsTotal();j++){ulong dl=HistoryDealGetTicket(j);long en=HistoryDealGetInteger(dl,DEAL_ENTRY);if(en==DEAL_ENTRY_OUT||en==DEAL_ENTRY_OUT_BY)hadOut=true;if(en==DEAL_ENTRY_IN)ovol+=HistoryDealGetDouble(dl,DEAL_VOLUME);}\n'
           '   if(HistoryOrderSelect(id))osl=HistoryOrderGetDouble(id,ORDER_SL);}\n'
           ' if(osl>0 && initial[k].side*(initial[k].fill-osl)>0){initial[k].sl=osl;double p2=0;if(OrderCalcProfit(initial[k].side>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,ovol>0?ovol:initial[k].volume,initial[k].fill,osl,p2))initial[k].risk=-p2;}\n'
           ' if(ovol>0)initial[k].volume=ovol;\n'
           ' S[s].trailDist=MathAbs(initial[k].fill-initial[k].sl);S[s].best=initial[k].fill;S[s].posId=id;S[s].partialDone=hadOut;S[s].pendSL=0;')

VWAP_OLD = '      TimeToStruct(rates[series_index].time,stamp);\n      const int key=stamp.year*1000+stamp.day_of_year;'
VWAP_NEW = ('      TimeToStruct(rates[series_index].time-RV_UtcOffset(),stamp);   // H10 CoTrader audit 2026-12-11: VWAP resets on the UTC day (tested on Exness UTC server time)\n'
            '      const int key=stamp.year*1000+stamp.day_of_year;')
VWAP_FN_ANCHOR = 'bool SpreadAllowed()\n'
VWAP_FN = ('int RV_UtcOffset()   // H10 2026-12-11: live broker offset rounded to 15 min; 0 in the tester (the tested Exness data is UTC)\n  {\n'
           '   if(MQLInfoInteger(MQL_TESTER)) return 0;\n'
           '   return (int)MathRound((double)(TimeTradeServer()-TimeGMT())/900.0)*900;\n  }\n\n')
VWAP_SPREAD_OLD = '   const double volume=RiskVolume(entry,stop);\n   if(volume<=0.0) return;\n'
VWAP_SPREAD_NEW = ('   const double volume=RiskVolume(entry,stop);\n   if(volume<=0.0) return;\n'
                   '   if(SymbolInfoDouble(_Symbol,SYMBOL_ASK)-SymbolInfoDouble(_Symbol,SYMBOL_BID)>0.10*MathAbs(entry-stop)) return;   // H10 2026-12-11: spread cap 10% of the stop distance (rollover)\n')


# ---- step 7 (Gold Breakout QL): a rejected placement no longer loses the setup until the next M30 bar (2026-12-14)
GB_VARS_OLD = 'datetime g_last = 0;\n'
GB_VARS_NEW = ('datetime g_last = 0;\n'
               'bool g_gb_retry = false, g_gb_retrying = false; datetime g_gb_bar = 0, g_gb_try = 0;   // audit step 7 2026-12-14: retry a rejected placement within the same bar\n')
GB_TICK_OLD = '   datetime now = TimeCurrent(); int off = SrvOff(); int mins = MinutesUtc(now - off);   // v1.20: UTC minutes on any broker\n'
GB_TICK_NEW = ('   g_gb_retrying = false;   // audit step 7: re-run this bar\'s placement every 2 s after a rejection (same bar only)\n'
               '   if(g_gb_retry) { if(iTime(_Symbol, _Period, 0) != g_gb_bar) g_gb_retry = false; else if(TimeCurrent() - g_gb_try >= 2) { g_gb_try = TimeCurrent(); g_gb_retry = false; g_last = 0; g_gb_retrying = true; } }\n'
               + GB_TICK_OLD)
GB_FAIL_OLD = '   if(!ok) Print("GBQL order rejected: ", g_trade.ResultRetcodeDescription());\n'
GB_FAIL_NEW = '   if(!ok) { Print("GBQL order rejected: ", g_trade.ResultRetcodeDescription(), " - retrying within this bar"); g_gb_retry = true; g_gb_bar = iTime(_Symbol, _Period, 0); g_gb_try = TimeCurrent(); }   // audit step 7\n'
GB_PASSED_OLD = ('   bool valid = (dir > 0 ? level > k.ask + lvl : level < k.bid - lvl);\n'
                 '   double v = (valid ? Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, level, sl) : 0.0);\n')
GB_PASSED_NEW = ('   bool valid = (dir > 0 ? level > k.ask + lvl : level < k.bid - lvl);\n'
                 '   if(!valid && g_gb_retrying && ot == 0 && (dir > 0 ? k.ask >= level : k.bid <= level) && (dir > 0 ? k.ask - level : level - k.bid) <= 0.10 * MathAbs(level - sl))\n'
                 '     {   // audit step 7: the order was rejected and price reached the level meanwhile: market entry while within 10% of the stop distance\n'
                 '      double mv = Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, dir > 0 ? k.ask : k.bid, sl);\n'
                 '      if(mv > 0) { bool mok = (dir > 0 ? g_trade.Buy(mv, _Symbol, 0.0, sl, tp, "GBQL") : g_trade.Sell(mv, _Symbol, 0.0, sl, tp, "GBQL"));\n'
                 '                   if(mok) Print("GBQL: setup kept after a rejected order - market entry at ", DoubleToString(dir > 0 ? k.ask : k.bid, dg), " (level ", DoubleToString(level, dg), ")");\n'
                 '                   else { Print("GBQL market entry rejected: ", g_trade.ResultRetcodeDescription()); g_gb_retry = true; g_gb_bar = iTime(_Symbol, _Period, 0); g_gb_try = TimeCurrent(); } }\n'
                 '      return;\n'
                 '     }\n'
                 '   double v = (valid ? Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, level, sl) : 0.0);\n')


def patch_gbql(t):
    if 'void PlaceSide(int dir' not in t or 'g_gb_retry' in t: return t
    t = sub1(t, GB_VARS_OLD, GB_VARS_NEW); t = sub1(t, GB_TICK_OLD, GB_TICK_NEW); t = sub1(t, GB_PASSED_OLD, GB_PASSED_NEW)
    assert t.count(GB_FAIL_OLD) == 2, t.count(GB_FAIL_OLD); return t.replace(GB_FAIL_OLD, GB_FAIL_NEW)


def patch_text(t):
    if OFFSET_OLD in t: t = t.replace(OFFSET_OLD, OFFSET_NEW)
    if TWG_OLD in t: t = sub1(t, TWG_OLD, TWG_NEW)
    if VWAP_OLD in t and 'RV_UtcOffset' not in t:
        t = sub1(t, VWAP_OLD, VWAP_NEW); t = sub1(t, VWAP_FN_ANCHOR, VWAP_FN + VWAP_FN_ANCHOR); t = sub1(t, VWAP_SPREAD_OLD, VWAP_SPREAD_NEW)
    t = patch_gbql(t)   # audit step 7 2026-12-14
    return t


def sources(folder):
    """Patch every strategy source in a package folder (idempotent). Returns the patched file names."""
    done = []
    for p in sorted(Path(folder).glob('*.mq*')):
        t = p.read_text(encoding='utf-8', errors='strict') if p.stat().st_size < 5_000_000 else ''
        n = patch_text(t)
        if n != t: p.write_text(n, encoding='utf-8'); done.append(p.name)
    return done


# ------------------------------------------------------------------------------------------------ installer (H2, H8) + probe
H8_OLD = "$selectedEntries=@(Select-CalyxEntries @($manifest.entries) $SkipEAs ([bool]($ValidateOnly -or -not $Interactive)) 'slug' 'label' 'symbol')   # owner 2026-11-11: one by one\n"
H8_NEW = (H8_OLD +
          "if($Phase -eq 'Challenge' -and @($selectedEntries | Where-Object {[string]$_.slug -eq 'relative-strength'}).Count){$selectedEntries=@($selectedEntries | Where-Object {[string]$_.slug -ne 'relative-strength'});Write-Host 'Relative Strength skipped: funded only (it is not in the simulated challenge roster).' -ForegroundColor Yellow}   # H8 CoTrader audit 2026-12-11\n"
          "Write-Host (\"Final roster ({0} EAs, phase {1}): {2}\" -f $selectedEntries.Count,$Phase,((@($selectedEntries | ForEach-Object {[string]$_.label})) -join ', ')) -ForegroundColor Cyan   # H8\n")


def firm_ps(s):
    """Read-CalyxFirmState text (build.py FIRM_PS) -> H2 version: a 7th argument with the probe's deal-history summary."""
    s = sub1(s, 'function Read-CalyxFirmState([string]$Mode, [double]$Size, [double]$HighWater, [double]$BestDay, [double]$Balance, [bool]$NoPrompt) {\n',
             'function Read-CalyxFirmState([string]$Mode, [double]$Size, [double]$HighWater, [double]$BestDay, [double]$Balance, [bool]$NoPrompt, $Hist=$null) {\n'
             '    # H2 CoTrader audit 2026-12-11: NEW is refused when the account has already traded; CONTINUE defaults are rebuilt from the deal history (read-only probe)\n'
             '    $traded = if ($Hist) { [int]$Hist.trade_deals } else { 0 }\n')
    s = sub1(s, "        if ($NoPrompt) { $Mode = if ($Size -gt 0) { 'CONTINUE' } else { 'NEW' } }",
             "        if ($NoPrompt) { $Mode = if ($Size -gt 0 -or $traded -gt 0) { 'CONTINUE' } else { 'NEW' } }")
    s = sub1(s, "    if ($Mode -eq 'NEW') {",
             "    if ($Mode -eq 'NEW' -and $traded -gt 0) { throw (\"This account already has {0} trade deals in its history. NEW would move every FTMO limit to today's balance: run again and answer CONTINUE.\" -f $traded) }\n"
             "    if ($Mode -eq 'NEW') {")
    s = sub1(s, "    if ($Size -le 0) { if ($NoPrompt) { throw 'CONTINUE needs -FirmAccountSize.' }; $Size = Read-Num 'FTMO account size, e.g. 10000' 0 }",
             "    $hSize = if ($Hist) { [double]$Hist.first_deposit } else { 0.0 }; $hHigh = if ($Hist) { [double]$Hist.high_water_eod } else { 0.0 }; $hBest = if ($Hist) { [double]$Hist.best_day } else { 0.0 }\n"
             "    if ($Hist) { Write-Host (\"Deal history (read-only): {0} trade deals; first deposit {1:N2}; highest end-of-day balance {2:N2}; best day {3:N2} (Prague days, today's server offset)\" -f $traded, $hSize, $hHigh, $hBest) }\n"
             "    if ($Size -le 0) { if ($NoPrompt) { if ($hSize -gt 0) { $Size = $hSize } else { throw 'CONTINUE needs -FirmAccountSize.' } } else { $Size = Read-Num (\"FTMO account size (Enter = first deposit {0:N2})\" -f $hSize) $hSize } }")
    s = sub1(s, "    if ($HighWater -le 0) { $def = [Math]::Max($Size, $Balance); if ($NoPrompt) { $HighWater = $def } else { $HighWater = Read-Num (\"Highest END-OF-DAY balance so far (MetriX; Enter = {0:N2})\" -f $def) $def } }",
             "    if ($HighWater -le 0) { $def = [Math]::Max($Size, $hHigh); if ($NoPrompt) { $HighWater = $def } else { $HighWater = Read-Num (\"Highest END-OF-DAY balance so far (MetriX; Enter = {0:N2} rebuilt from the history)\" -f $def) $def } }")
    s = sub1(s, "    if (-not $NoPrompt -and $BestDay -eq 0) { $BestDay = Read-Num 'Best single-day PROFIT so far (Enter = 0)' 0 }",
             "    if ($BestDay -eq 0) { if ($NoPrompt) { $BestDay = [Math]::Max(0.0, $hBest) } else { $BestDay = Read-Num (\"Best single-day PROFIT so far (Enter = {0:N2} rebuilt from the history)\" -f [Math]::Max(0.0, $hBest)) ([Math]::Max(0.0, $hBest)) } }")
    return s


def firm_call(s):
    return sub1(s, "$firm=Read-CalyxFirmState $AccountState $FirmAccountSize $FirmHighWater $FirmBestDay ([double]$probe.account.balance) ([bool]($ValidateOnly -or -not $Interactive))",
                "$firm=Read-CalyxFirmState $AccountState $FirmAccountSize $FirmHighWater $FirmBestDay ([double]$probe.account.balance) ([bool]($ValidateOnly -or -not $Interactive)) $probe.history")


def installer(s):
    return sub1(s, H8_OLD.replace('\n', '\r\n') if '\r\n' in s else H8_OLD, (H8_NEW.replace('\n', '\r\n') if '\r\n' in s else H8_NEW))


PROBE_OLD = "            positions=len(positions), orders=len(orders),\n"
PROBE_NEW = ("            positions=len(positions), orders=len(orders), history=history_summary(),   # H2 CoTrader audit 2026-12-11 (read-only)\n")
PROBE_FN = r'''

def prague_offset(utc):   # CET / CEST (last Sunday of March / October, 01:00 UTC)
    import datetime as dt
    def last_sunday(y, m):
        d = dt.datetime(y, m, 31, 1, tzinfo=dt.timezone.utc)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    return 7200 if last_sunday(utc.year, 3) <= utc < last_sunday(utc.year, 10) else 3600


def history_summary():
    """H2 2026-12-11: read-only summary of the account's deal history: trade deals, first deposit, highest Prague end-of-day balance, best day.
    Deal times are server time; converted with today's server offset (rounded to 15 min), so a DST change can move a day boundary by one hour."""
    import datetime as dt
    deals = mt5.history_deals_get(dt.datetime(2000, 1, 1), dt.datetime.now() + dt.timedelta(days=2))
    if deals is None: return dict(ok=False)
    tick = None
    for s in (mt5.positions_get() or []): tick = mt5.symbol_info_tick(s.symbol); break
    if tick is None:
        for name in ('EURUSD', 'XAUUSD', 'USDJPY'):
            if mt5.symbol_select(name, True) and mt5.symbol_info_tick(name): tick = mt5.symbol_info_tick(name); break
    off = round((tick.time - time.time()) / 900) * 900 if tick and abs(tick.time - time.time()) < 14 * 3600 + 600 else 0
    bal = 0.0; first = 0.0; trades = 0; days = {}; order = []
    for d in sorted(deals, key=lambda x: (x.time_msc, x.ticket)):
        net = d.profit + d.commission + d.swap + d.fee
        if d.type in (0, 1): trades += 1
        elif first == 0.0 and net > 0: first = net
        u = dt.datetime.fromtimestamp(d.time - off, dt.timezone.utc); day = (u + dt.timedelta(seconds=prague_offset(u))).date()
        if day not in days: days[day] = [bal, 0.0]; order.append(day)
        bal += net
        if d.type in (0, 1): days[day][1] += net
    eod = []; b = 0.0
    for i, day in enumerate(order):
        b = days[order[i + 1]][0] if i + 1 < len(order) else bal
        if i + 1 < len(order) or day < (dt.datetime.utcnow() + dt.timedelta(seconds=3600)).date(): eod.append(b)
    return dict(ok=True, trade_deals=trades, first_deposit=round(first, 2), high_water_eod=round(max(eod) if eod else first, 2),
                best_day=round(max([v[1] for v in days.values()] + [0.0]), 2), server_offset_seconds=off)
'''


def probe(p):
    if 'history_summary' in p: return p
    p = sub1(p, PROBE_OLD, PROBE_NEW)
    return sub1(p, "\n\ndef main():", PROBE_FN + "\n\ndef main():")
