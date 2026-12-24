"""Firm rules for the Best 1-Step guard (owner 2026-12-24: build every profile on every prop firm, guarded + no guard).

guard(g) takes the Best 1-Step guard text (Best 1-Step/build.py guard_text(), all its patches applied) and adds inputs whose DEFAULTS reproduce the
old behaviour exactly, so a guard built with defaults = the installed FTMO 1-Step guard. The firm installers set them per firm / phase from
FIRMS.json (official pages read 2026-12-24, Three Profiles 2026-12-24/firm_guards/RULES_CHECK_2026-12-24.md) and the guard picks of the
firm guard search (Three Profiles 2026-12-24/firm_guards/SEARCH-<profile>.json).

New inputs (default = old):
  FirmFloorStatic=false          true = max loss is STATIC: floor = account size x (1 - max loss %)  (FTMO 2-Step, FundingPips, The5ers, FundedNext)
  FirmDailyEquityBasis=false     true = daily loss measured from the HIGHER of the day-start balance and the day-start equity (FundingPips, The5ers, FundedNext).
                                 The day-start equity is the equity the guard sees at its first pulse of the new day (stored per day, all charts share it).
  FirmServerDay=false            true = the trading day resets at broker server midnight (FundingPips / The5ers / FundedNext) instead of Prague midnight (FTMO)
  FirmBestDayRule=true           false = no FTMO 1-Step best-day condition before the target stop
  FirmMinTradingDays=0           target stop only once this many trading days (a day with an opened position) are reached
  FirmMinProfitableDays=0        ... and this many profitable days (closed day net >= FirmProfitableDayPercent of the account size; The5ers 3 x 0.5%)
  FirmProfitableDayPercent=0.5
  FirmCloseAtTarget=false        challenge: close every position and delete every pending order once equity >= target and the day rules are met (sim rule Tg)
  FirmDayLatchPercent=0          no new entries for the rest of the day once equity <= day anchor - this % of the account size (sim rule Ld)
  FirmHardDayClosePercent=0      close everything and stop for the day once equity <= day anchor - this % (sim rule Hc)
  FirmMaxEntriesPerDay=7         old constant (0 = off; the firm simulations have no daily entry cap)
  FirmMaxLossesPerDay=3          old constant (0 = off)
  FTMO1DailyReservePercent may now be 0 = no projected daily reserve (sim rule Dr off).
Close-all uses the guard's real OrderSend (strategies are redirected to FTMOOrderSend; the guard itself is not) and touches EVERY position / order on the
account (the simulations close the whole portfolio), throttled to one attempt every 2 s per chart.
"""
import re


def sub1(t, a, b):
    n = t.count(a); assert n == 1, ('firm_rules: expected 1 match', a[:90], n); return t.replace(a, b)


INPUTS = '''input bool   FirmFloorStatic=false;        // Firm rules 2026-12-24: true = static max loss (account size x (1 - max loss %)); false = FTMO 1-Step EOD trailing
input bool   FirmDailyEquityBasis=false;   // true = daily loss from the higher of the day-start balance and day-start equity
input bool   FirmServerDay=false;          // true = day resets at broker server midnight; false = Prague midnight (FTMO)
input bool   FirmBestDayRule=true;         // false = no FTMO 1-Step best-day condition before the target stop
input int    FirmMinTradingDays=0;         // target stop only after this many trading days
input int    FirmMinProfitableDays=0;      // ... and this many profitable days (The5ers)
input double FirmProfitableDayPercent=0.5; // profitable day = closed day net >= this % of the account size
input bool   FirmCloseAtTarget=false;      // challenge: close all positions / delete all orders once the target and day rules are met
input double FirmDayLatchPercent=0.0;      // no new entries today once equity <= day anchor - this % (0 = off)
input double FirmHardDayClosePercent=0.0;  // close all + stop today once equity <= day anchor - this % (0 = off)
input int    FirmMaxEntriesPerDay=7;       // 0 = off
input int    FirmMaxLossesPerDay=3;        // 0 = off
int firm_trading_days=0,firm_profitable_days=0;
'''

CLOSE_ALL = '''
// Firm rules 2026-12-24: close the whole portfolio (every position, every pending order on the account); real OrderSend (the guard is not redirected)
datetime firm_close_try=0;
void FirmCloseAll(const string why) {
   if(TimeLocal()-firm_close_try<2)return;
   firm_close_try=TimeLocal();int n=0;
   for(int k=OrdersTotal()-1;k>=0;k--){ulong o=OrderGetTicket(k);if(o==0)continue;MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_REMOVE;q.order=o;if(OrderSend(q,res))n++;}
   for(int i=PositionsTotal()-1;i>=0;i--) {
      ulong t=PositionGetTicket(i);if(t==0)continue;
      MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_DEAL;q.position=t;q.symbol=PositionGetString(POSITION_SYMBOL);q.volume=PositionGetDouble(POSITION_VOLUME);
      q.magic=PositionGetInteger(POSITION_MAGIC);q.deviation=50;MqlTick tk={};if(!SymbolInfoTick(q.symbol,tk))continue;
      if(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY){q.type=ORDER_TYPE_SELL;q.price=tk.bid;}else{q.type=ORDER_TYPE_BUY;q.price=tk.ask;}
      q.type_filling=ORDER_FILLING_IOC;if(!FTMOMarketFilling(q.symbol,q.type_filling))continue;
      if(OrderSend(q,res) && (res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_DONE_PARTIAL))n++;
   }
   PrintFormat("Firm rules: close all (%s): %d request(s) done",why,n);
}
bool FirmDaysMet(){return firm_trading_days>=FirmMinTradingDays && firm_profitable_days>=FirmMinProfitableDays;}
'''


def guard(g):
    # inputs after the best-day input (present in every Best 1-Step guard)
    g = sub1(g, 'input double FTMO1BestDayCapPercent=4.5;   // guard: no new entries today once today P&L >= this (0 = off)\n',
             'input double FTMO1BestDayCapPercent=4.5;   // guard: no new entries today once today P&L >= this (0 = off)\n' + INPUTS)
    # static floor
    g = sub1(g, 'double FTMOHardFloor(){return FTMO1HighWater()-FTMOInitial()*FTMO1MaxLossPercent/100.0;}',
             'double FTMOHardFloor(){if(FirmFloorStatic)return FTMOInitial()*(1.0-FTMO1MaxLossPercent/100.0);return FTMO1HighWater()-FTMOInitial()*FTMO1MaxLossPercent/100.0;}')
    # reserve may be 0 (= off)
    g = sub1(g, 'double FTMODailyReserve(){return FTMOInitial()*FTMO1DailyReservePercent/100.0;}',
             'double FTMODailyReserve(){return FTMO1DailyReservePercent<=0?1e300:FTMOInitial()*FTMO1DailyReservePercent/100.0;}   // Firm rules: 0 = no reserve')
    g = sub1(g, 'FTMO1DailyReservePercent>0 && FTMO1DailyReservePercent<FTMO1DailyLossPercent', 'FTMO1DailyReservePercent>=0 && FTMO1DailyReservePercent<FTMO1DailyLossPercent')
    # server-midnight day
    g = sub1(g, 'int FTMODay(const datetime utc) {\n   MqlDateTime t={};TimeToStruct(utc+FTMOPragueOffset(utc),t);',
             'int FTMODay(const datetime utc) {\n   MqlDateTime t={};\n'
             '   if(FirmServerDay){int so=(int)MathRound((double)(TimeTradeServer()-TimeGMT())/900.0)*900;TimeToStruct(utc+so,t);return t.year*10000+t.mon*100+t.day;}   // Firm rules: broker server day\n'
             '   TimeToStruct(utc+FTMOPragueOffset(utc),t);')
    # ledger: trading days already counted (trading_days); profitable days from the per-day net; equity day-start basis
    g = sub1(g, '      if(dday!=cur){if(cur>=0){hwm=MathMax(hwm,FTMOReferenceBalance+cum);best=MathMax(best,day_net);}cur=dday;day_net=0;}',
             '      if(dday!=cur){if(cur>=0){hwm=MathMax(hwm,FTMOReferenceBalance+cum);best=MathMax(best,day_net);if(day_net>=FTMOInitial()*FirmProfitableDayPercent/100.0-1e-9)npd++;}cur=dday;day_net=0;}')
    g = sub1(g, 'double delta=0,cum=0,day_net=0,best=MathMax(0.0,FTMO1BestDaySeed),hwm=MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);int cur=-1;',
             'double delta=0,cum=0,day_net=0,best=MathMax(0.0,FTMO1BestDaySeed),hwm=MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);int cur=-1,npd=0;')
    g = sub1(g, '   anchor=AccountInfoDouble(ACCOUNT_BALANCE)-delta;',
             '   if(cur>=0 && cur<today && day_net>=FTMOInitial()*FirmProfitableDayPercent/100.0-1e-9)npd++;   // Firm rules: the last finished day\n'
             '   anchor=AccountInfoDouble(ACCOUNT_BALANCE)-delta;\n'
             '   if(FirmDailyEquityBasis){string ek=FTMOKey("EQMID_"+IntegerToString(today));if(GlobalVariableCheck(ek))anchor=MathMax(anchor,GlobalVariableGet(ek));}   // Firm rules: higher of day-start balance / equity')
    g = sub1(g, '   ftmo_entries=ArraySize(opened);ftmo_days=ArraySize(trading_days);losses=0;',
             '   ftmo_entries=ArraySize(opened);ftmo_days=ArraySize(trading_days);losses=0;firm_trading_days=ftmo_days;firm_profitable_days=npd;')
    # entry checks: day latch, entry / loss caps as inputs, target stop with the day rules
    g = sub1(g, '   if(equity<=anchor-FTMODailyReserve())FTMOLatch(daystop,"daily loss reserve reached");\n   if(GlobalVariableCheck(breach)',
             '   if(equity<=anchor-FTMODailyReserve())FTMOLatch(daystop,"daily loss reserve reached");\n'
             '   if(FirmDayLatchPercent>0 && equity<=anchor-FTMOInitial()*FirmDayLatchPercent/100.0)FTMOLatch(daystop,"firm day latch reached");\n   if(GlobalVariableCheck(breach)')
    g = sub1(g, '   if(ftmo_entries>=7 || losses>=3)return FTMOReject(result,"daily entries/losses cap");',
             '   if((FirmMaxEntriesPerDay>0 && ftmo_entries>=FirmMaxEntriesPerDay) || (FirmMaxLossesPerDay>0 && losses>=FirmMaxLossesPerDay))return FTMOReject(result,"daily entries/losses cap");')
    g = sub1(g, '   if(FTMOPhase==1 && balance>=target && ftmo1_best_day<=0.5*(balance-FTMOInitial())+0.005)',
             '   if(FTMOPhase==1 && balance>=target && (!FirmBestDayRule || ftmo1_best_day<=0.5*(balance-FTMOInitial())+0.005) && FirmDaysMet())')
    # pulse: store the day-start equity, day latch, hard day close, close at target
    g = sub1(g, '   double anchor=GlobalVariableGet(anchorKey),equity=AccountInfoDouble(ACCOUNT_EQUITY);\n   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(FTMOKey("BREACHED_"',
             '   double anchor=GlobalVariableGet(anchorKey),equity=AccountInfoDouble(ACCOUNT_EQUITY);\n'
             '   if(FirmDailyEquityBasis){string ek=FTMOKey("EQMID_"+IntegerToString(day));if(!GlobalVariableCheck(ek)){GlobalVariableSet(ek,equity);if(equity>anchor){anchor=equity;GlobalVariableSet(anchorKey,anchor);}}}   // Firm rules: first pulse of the day\n'
             '   if(FirmDayLatchPercent>0 && equity<=anchor-FTMOInitial()*FirmDayLatchPercent/100.0)FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"firm day latch reached");\n'
             '   if(FirmHardDayClosePercent>0 && equity<=anchor-FTMOInitial()*FirmHardDayClosePercent/100.0){FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"firm hard day stop");FirmCloseAll("hard day stop");}\n'
             '   if(FirmCloseAtTarget && FTMOPhase==1 && equity>=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0) && FirmDaysMet()){FTMOLatch(FTMOKey("TARGET_"+IntegerToString(FTMOStartUtcTime)),"target reached: closing all");FirmCloseAll("target reached");}\n'
             '   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(FTMOKey("BREACHED_"')
    # target latch blocks new entries like the other latches
    g = sub1(g, 'if(GlobalVariableCheck(breach) || GlobalVariableCheck(daystop) || GlobalVariableCheck(FTMOKey("UNCERTAIN")))return FTMOReject(result,"latched loss stop: review required");',
             'if(GlobalVariableCheck(breach) || GlobalVariableCheck(daystop) || GlobalVariableCheck(FTMOKey("UNCERTAIN")))return FTMOReject(result,"latched loss stop: review required");\n'
             '   if(GlobalVariableCheck(FTMOKey("TARGET_"+IntegerToString(FTMOStartUtcTime))))return FTMOReject(result,"target reached and closed: next phase / new account");')
    # close-all helper before the pulse
    g = sub1(g, '// Observation never suppresses strategy management after the account is verified.\n', CLOSE_ALL + '// Observation never suppresses strategy management after the account is verified.\n')
    g = sub1(g, 'Prague daily reset; news OFF.', '%s daily reset; floor %s; news per installer.')
    g = sub1(g, ',FTMORiskCap(),FTMOExpectedCurrency,FTMOReferenceBalance,FTMOInitial(),FTMOHardFloor());\n   return INIT_SUCCEEDED;',
             ',FTMORiskCap(),FTMOExpectedCurrency,FTMOReferenceBalance,FTMOInitial(),FTMOHardFloor(),FirmServerDay?"server":"Prague",FirmFloorStatic?"static":"EOD trailing");\n   return INIT_SUCCEEDED;')
    assert re.search(r'input bool\s+FirmFloorStatic=false;', g)
    return g
