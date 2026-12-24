"""2026-12-24 owner: "build new rules + ustec 2% for both phases and UPDATE ALL BATS and push" (evidence: Guard Fit Instead Of Block 2026-12-24/, NEW_US2).
Guard (defaults reproduce the old behaviour exactly):
  FTMOShrinkToFit=false     true = an entry that does not fit under the total open-risk cap, the symbol cap, the daily reserve (and the floor buffer when that stop is ON)
                            is opened SMALLER to the room left (lots rounded DOWN) instead of being refused; refused only if the room is below the broker minimum lot
                            or below FTMOShrinkMinPercent of the balance. Every limit still holds exactly (the stop distance is unchanged, only the size).
  FTMOShrinkMinPercent=0.1  smallest shrunk entry, % of the current balance
  FTMOSymbolRiskPercent=0   > 0 = this chart's same-symbol cap is this % of the current balance (used: 2.0 on USTEC charts) instead of FTMOSymbolRiskMultiple x the
                            per-entry cap; only when the symbol cap is ON (multiple > 0). The 2.5% total cap and the daily reserve still apply on top.
Installer (Best 1-Step, both phases): FTMOShrinkToFit=true, USTEC charts FTMOSymbolRiskPercent=2.0, FTMO1BestDayCapPercent 4.5 -> 4.9.
The "3-second refusal" of the replay needs no change: the live guard already waits out the 3 s entry reconciliation (H5, up to 12 s) instead of refusing."""


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


def guard(g):
    g = sub1(g, 'input double FTMOSymbolRiskMultiple=3.0;',
             'input double FTMOSymbolRiskPercent=0.0;   // 2026-12-24 owner: > 0 = this chart\'s same-symbol cap is this % of the balance (USTEC charts 2.0); needs the symbol cap ON\n'
             'input bool   FTMOShrinkToFit=false;       // 2026-12-24 owner: an entry that does not fit the open-risk / symbol / daily-reserve room is opened smaller to the room left instead of refused\n'
             'input double FTMOShrinkMinPercent=0.1;    // 2026-12-24: smallest shrunk entry, % of the balance (below it, or below the minimum lot, the entry is refused)\n'
             'input double FTMOSymbolRiskMultiple=3.0;')
    a = 'double FTMOSymbolRiskCap(){return FTMOSymbolRiskMultiple<=0?DBL_MAX:FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}'
    g = sub1(g, a, 'double FTMOSymbolRiskCap(){if(FTMOSymbolRiskMultiple<=0)return DBL_MAX;if(FTMOSymbolRiskPercent>0)return FTMORiskBase()*FTMOSymbolRiskPercent/100.0;'
                   'return FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}   // 2026-12-24: per-chart % override (USTEC 2%)')
    a = ('   if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");\n')
    g = sub1(g, a, a +
             '   if(FTMOShrinkToFit) {   // 2026-12-24 owner: open smaller to the room left under the caps instead of refusing (stop distance unchanged)\n'
             '      double base0=MathMin(equity,balance-reserve);\n'
             '      double room=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymbolRiskCap()-same,FTMODailyReserve()-(anchor-base0)));\n'
             '      if(FTMO1FloorStop)room=MathMin(room,base0-FTMOEquityBuffer());\n'
             '      if(risk>room+1e-7) {\n'
             '         double v2=(room>0 && unit>0)?FTMOLotsDown(room/unit,step):0;\n'
             '         if(v2<vmin-1e-9 || unit*v2<FTMORiskBase()*FTMOShrinkMinPercent/100.0-1e-7)return FTMOReject(result,"no room left under the risk caps (shrink)");\n'
             '         PrintFormat("Calyx guard: entry shrunk to fit the risk caps, %.2f -> %.2f lots, risk %.2f -> %.2f",volume,v2,risk,unit*v2);\n'
             '         volume=v2;risk=unit*v2;\n'
             '      }\n'
             '   }\n')
    return log(g)


LOG = r"""string ftmo_log_sym="";long ftmo_log_magic=0;double ftmo_log_vol=0;bool ftmo_log_on=false;   // 2026-12-24 owner: blocked-entry log
void FTMOLogEntry(const string what,const string why) {   // one CSV row per blocked / shrunk entry: Common\Files\Calyx Blocked Entries\<login>.csv
   if(ftmo_dry || !ftmo_log_on)return;
   string dk="CBL_"+IntegerToString(ftmo_log_magic)+"_"+IntegerToString((long)FTMOHash(what+why));   // the same EA + reason is written at most once a minute (EAs retry every few seconds)
   if(GlobalVariableCheck(dk) && TimeLocal()<GlobalVariableGet(dk))return;
   GlobalVariableSet(dk,(double)(TimeLocal()+60));
   string fn="Calyx Blocked Entries\\"+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+".csv";
   bool fresh=!FileIsExist(fn,FILE_COMMON);
   int h=FileOpen(fn,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE)return;
   FileSeek(h,0,SEEK_END);
   if(fresh)FileWriteString(h,"server_time,utc_time,ea,magic,symbol,lots,result,reason,balance,equity\r\n");
   string r=why;StringReplace(r,",",";");
   FileWriteString(h,StringFormat("%s,%s,%s,%I64d,%s,%.2f,%s,%s,%.2f,%.2f\r\n",TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS),TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),
                   MQLInfoString(MQL_PROGRAM_NAME),ftmo_log_magic,ftmo_log_sym,ftmo_log_vol,what,r,AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY)));
   FileClose(h);
}
"""


def log(g):
    g = sub1(g, 'bool FTMOReject(MqlTradeResult &result,const string why) {\n', LOG + 'bool FTMOReject(MqlTradeResult &result,const string why) {\n   FTMOLogEntry("BLOCKED",why);\n')
    g = sub1(g, 'bool FTMOOrderSend(const MqlTradeRequest &request,MqlTradeResult &result) {\n   MqlTradeRequest r=request;', 'bool FTMOOrderSend(const MqlTradeRequest &request,MqlTradeResult &result) {\n   MqlTradeRequest r=request;\n'
             '   ftmo_log_sym=r.symbol;ftmo_log_magic=(long)r.magic;ftmo_log_vol=r.volume;ftmo_log_on=!(r.action==TRADE_ACTION_DEAL && r.position>0) && r.action!=TRADE_ACTION_SLTP && r.action!=TRADE_ACTION_REMOVE;   // 2026-12-24 blocked-entry log: entries only')
    g = sub1(g, '         volume=v2;risk=unit*v2;\n', '         FTMOLogEntry("SHRUNK",StringFormat("%.2f -> %.2f lots to fit the risk caps (risk %.2f -> %.2f)",volume,v2,risk,unit*v2));\n         volume=v2;risk=unit*v2;\n')
    return g


def installer(s):
    nl = '\r\n' if "$inputs['FTMO1BestDayCapPercent']='4.5'\r\n" in s else '\n'
    s = sub1(s, "    $inputs['FTMO1BestDayCapPercent']='4.5'" + nl,
             "    $inputs['FTMO1BestDayCapPercent']='4.9'   # 2026-12-24 owner: best-day stop 4.9% (was 4.5%)" + nl +
             "    $inputs['FTMOShrinkToFit']='true';$inputs['FTMOShrinkMinPercent']='0.1';$inputs['FTMOSymbolRiskPercent']=if([string]$entry.symbol -eq 'USTEC'){'2.0'}else{'0.0'}   # 2026-12-24 owner: shrink-to-fit + USTEC 2%" + nl)
    return s
