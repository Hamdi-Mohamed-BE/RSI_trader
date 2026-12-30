#ifndef CALYX_PROP_READY_GUARD
#define CALYX_PROP_READY_GUARD
// CoTrader audit 2026-12-11: H1 H3 H4 H5 H6 H7 applied by Best 1-Step/audit_fixes.py
#include "CalyxNoOpposite.mqh"   // Best 1-Step 2026-11-17: no-opposite rule (InpCalyxNoOpposite), checked inside the guard lock
// ftmo 1_step 2026-11-04: derived from the broker-neutral Prop Ready guard for the FTMO 1-Step rules: 10% max loss trailing
// the highest end-of-day balance, 3% max daily loss from the midnight balance, best day <= 50% of total profit.
// Broker-neutral FTMO 1-Step builds. Admission guard, NOT a guaranteed loss limiter.
// Legacy FTMO input/function names preserve the strategy wrapper interface only.
// Fixed allocation is in ACCOUNT CURRENCY, not necessarily USD. No account switching,
// liquidation, asynchronous execution or permission to use netting accounts.
input int FTMOAllocationMode=0; // 0=fixed account-currency amount, 1=current equity %
input double FTMOAllocationValue=50.0;
input double FTMOEntryRiskFactor=1.0; // Best 1-Step 2026-11-18: entry size factor for this chart only (Nasdaq 5M 0.75); total / symbol caps unchanged
input double FTMORiskCapPercent=0.5; // per-entry cap, % of the saved reference balance; the installer sets it to the chosen risk (2026-10-30). Totals: the two multiples below
input double FTMOOpenRiskPercent=2.5;   // 2026-12-09 owner: total loss if EVERY stop loss (positions + pending orders) is hit <= this % of the reference balance; 0 = use FTMOTotalRiskMultiple
input double FTMOTotalRiskMultiple=4.5; // total open stop risk = this x the per-entry cap; 0 = no total cap (installer: 4.5 / 6 / 8 / none, 2026-11-03)
input double FTMOMinLotMaxMultiple=0.0; // 2026-11-25: if even the broker minimum lot risks more than the budget, trade the minimum lot when it risks at most this x the per-entry cap; 0 = skip (old rule). Every package SET sets 2.0 (owner: "minimum lot up to 2x for all bats")
input double FTMOSymbolRiskPercent=0.0;   // 2026-12-24 owner: > 0 = this chart's same-symbol cap is this % of the balance (USTEC charts 2.0); needs the symbol cap ON
input bool   FTMOPriorityClose=false;     // 2026-12-30 owner (P5): close lower-ranked OTHER EA positions at >= FTMOPriorityMinR open profit to make room for this entry
input string FTMOPriorityRanks="";        // "magic:rank,..." higher = better (installer: 2022-23 average R per trade)
input double FTMOPriorityMinR=0.5;        // only positions with open profit >= this x their initial stop risk are closed
input int    FTMOPriorityTriggerMin=-1000000;   // only EAs ranked >= this may close others (installer 100 = Morning Momentum, ONB, NEB only)
input bool   FTMOPendingNoRisk=false;     // 2026-12-30 owner: pending orders do not count in the risk caps until they fill; market entries come first, breakout stop orders are resized to the room left
input bool   FTMOShrinkToFit=false;       // 2026-12-24 owner: an entry that does not fit the open-risk / symbol / daily-reserve room is opened smaller to the room left instead of refused
input double FTMOShrinkMinPercent=0.1;    // 2026-12-24: smallest shrunk entry, % of the balance (below it, or below the minimum lot, the entry is refused)
input double FTMOSymbolRiskMultiple=3.0; // same-symbol open stop risk = this x the per-entry cap; 0 = no per-symbol cap (installer: 3 / none)
input long   FTMOExpectedLogin=0;
input string FTMOExpectedServer="";
input string FTMOExpectedSymbol="";
input string FTMOExpectedCurrency="";
input double FTMOReferenceBalance=0.0; // Flat-account baseline frozen by installer
input long FTMOStartUtcTime=0; // UTC Unix seconds; frozen, never reset on reinstall
input int    FTMOPhase=1; // 1=FTMO 1-Step challenge (target + best-day rule), 3=funded / continuous (no target stop)
input double FTMO1TargetPercent=10.0;      // 1-Step profit target, % of the initial capital
input double FTMO1MaxLossPercent=10.0;     // firm max loss, % of the initial capital below the highest end-of-day balance
input double FTMO1DailyLossPercent=3.0;    // firm max daily loss, % of the initial capital from the midnight balance
input double FTMO1FloorBufferPercent=2.0;  // guard: new entries need projected equity >= trailing floor + this
input double FTMO1DailyReservePercent=2.5; // guard: projected daily loss <= this; the day latches here
input double FTMO1BestDayCapPercent=4.5;   // guard: no new entries today once today P&L >= this (0 = off)
input bool   FirmFloorStatic=false;        // Firm rules 2026-12-24: true = static max loss (account size x (1 - max loss %)); false = FTMO 1-Step EOD trailing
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
input bool   FTMO1FloorStop=true;        // 2026-12-04: false = no floor-buffer entry stop (equity may fall to the firm floor; the account can be lost). Installer: -FloorStop
input double FTMOInitialBalance=0.0;   // 2026-12-08: firm account size when CONTINUING an account (0 = FTMOReferenceBalance); FTMO limits are % of this
input double FTMO1HighWaterSeed=0.0;   // 2026-12-08: FTMO highest end-of-day balance before this install (0 = none)
input double FTMO1BestDaySeed=0.0;     // 2026-12-08: best single-day profit before this install (0 = none)
double FTMOInitial(){return FTMOInitialBalance>0?FTMOInitialBalance:FTMOReferenceBalance;}
input bool   FTMOAllowStopOrders=false; // 2026-12-09: true on the Gold Breakout chart only: BUY / SELL STOP orders with an SL pass every entry check at placement and count as open risk
input long   FTMOOcoPairMagic=26120301;
input long   FTMOOcoPairMagic2=26122531;   // Steady 12 2026-12-25: BTC Gold Breakout pair also counts once; 0 = off   // 2026-12-24 owner: this magic's buy + sell stop pair counts ONCE (larger side) in the open-risk caps; 0 = sum (old)
input long   FTMOStopOrderMagic=0;      // 2026-12-09: that chart deletes its own stop orders (this magic) when latched / at the daily reserve / at the best-day cap
input bool   FTMOStopOrdersNoChecks=false; // 2026-12-09 owner "always placed no matter what": that chart's stop orders skip EVERY guard check (size = selected risk, else the broker minimum lot) and are never deleted by the guard
input bool   FTMOGapBlock=false;   // 2026-12-30 owner: FTMO 'gap trading' - true = no new entries / stop orders on a symbol while the Calyx Weekend Flat helper marks it (CGB_<symbol>, from 2 h before a >= 2 h close); false = old behaviour
input bool   FTMOAcceptWithdrawals=true;  // 2026-12-04: a balance WITHDRAWAL after deployment (FTMO reward) re-bases the trailing high-water mark instead of failing closed; deposits still fail closed

double FTMORiskBase(){double b=AccountInfoDouble(ACCOUNT_BALANCE);return MathIsValidNumber(b)&&b>0?b:FTMOReferenceBalance;}   // owner 2026-12-14: risk = % of the CURRENT balance
double FTMORiskCap(){return FTMORiskBase()*FTMORiskCapPercent/100.0*MathMax(0.05,MathMin(1.0,FTMOEntryRiskFactor));}
double FTMOTotalRiskCap(){if(FTMOOpenRiskPercent>0)return FTMORiskBase()*FTMOOpenRiskPercent/100.0;return FTMOTotalRiskMultiple<=0?DBL_MAX:FTMORiskBase()*FTMORiskCapPercent*(FTMOTotalRiskMultiple/100.0);}
double FTMOSymbolRiskCap(){if(FTMOSymbolRiskMultiple<=0)return DBL_MAX;if(FTMOSymbolRiskPercent>0)return FTMORiskBase()*FTMOSymbolRiskPercent/100.0;return FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}   // 2026-12-24: per-chart % override (USTEC 2%)
double FTMODailyReserve(){return FTMO1DailyReservePercent<=0?1e300:FTMOInitial()*FTMO1DailyReservePercent/100.0;}   // Firm rules: 0 = no reserve
// Highest Prague-midnight balance since this install (FTMOLedger stores it); never below the initial capital.
double FTMO1HighWater(){string k=FTMOKey("HWM_"+IntegerToString(FTMOStartUtcTime));
   return GlobalVariableCheck(k)?GlobalVariableGet(k):MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);}   // H3 2026-12-14: the ledger value (re-based after a reward) wins; it already starts at max(install balance, seed)
double FTMOHardFloor(){if(FirmFloorStatic)return FTMOInitial()*(1.0-FTMO1MaxLossPercent/100.0);return FTMO1HighWater()-FTMOInitial()*FTMO1MaxLossPercent/100.0;}
double FTMOEquityBuffer(){return FTMOHardFloor()+FTMOInitial()*FTMO1FloorBufferPercent/100.0;}
double FTMODailyHardLoss(){return FTMOInitial()*FTMO1DailyLossPercent/100.0;}
double ftmo1_best_day=0; // best single-day net since the install (FTMOLedger)

bool FTMOCapMultipleValid(const double m){return MathIsValidNumber(m) && (m==0 || (m>=1 && m<=20));}   // 0 = that cap OFF
bool FTMOAllocationValid() {
   return FTMOAllocationMode>=0 && FTMOAllocationMode<=1 && MathIsValidNumber(FTMOAllocationValue)
      && FTMOAllocationValue>0 && (FTMOAllocationMode==0 || FTMOAllocationValue<=10)
      && MathIsValidNumber(FTMORiskCapPercent) && FTMORiskCapPercent>0 && FTMORiskCapPercent<=2.0
      && FTMOCapMultipleValid(FTMOTotalRiskMultiple) && FTMOCapMultipleValid(FTMOSymbolRiskMultiple)
      && FTMO1TargetPercent>0 && FTMO1MaxLossPercent>0 && FTMO1DailyLossPercent>0 && FTMO1FloorBufferPercent>=0
      && FTMO1DailyReservePercent>=0 && FTMO1DailyReservePercent<FTMO1DailyLossPercent && FTMO1BestDayCapPercent>=0;   // 3% daily reserve admits at most ~2.4% per entry
}
double FTMOAllocationBudget() {
   if(!FTMOAllocationValid())return 0;
   double requested=FTMOAllocationMode==0?FTMOAllocationValue:AccountInfoDouble(ACCOUNT_BALANCE)*FTMOAllocationValue/100.0;   // owner 2026-12-14: balance, not equity
   return MathIsValidNumber(requested)&&requested>0?MathMin(FTMORiskCap(),requested):0;
}

datetime ftmo_last_log=0;
// Stable account/server identity, deliberately NOT deployment start/reference, so
// rerunning an installer cannot clear latched stops. Two hashes keep keys <=63 chars.
string FTMOIdentity() {
   uint a=2166136261,b=5381;
   for(int i=0;i<StringLen(FTMOExpectedServer);i++) {
      uint c=(uint)StringGetCharacter(FTMOExpectedServer,i);
      a=(a^c)*16777619;
      b=((b<<5)+b)^c;
   }
   return "STF"+IntegerToString(FTMOExpectedLogin)+"_"+StringFormat("%08X%08X",a,b);
}
string FTMOKey(const string suffix){return FTMOIdentity()+"_"+suffix;}
void FTMONote(const string why) {
   if(TimeLocal()-ftmo_last_log>=60) {
      Print("FTMO 1-Step: ",why);ftmo_last_log=TimeLocal();
   }
}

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
bool FTMOAccountOK() {
   return !MQLInfoInteger(MQL_TESTER) && FTMOExpectedLogin>0 &&
      StringLen(FTMOExpectedServer)>0 && StringLen(FTMOExpectedCurrency)>0 &&
      MathIsValidNumber(FTMOReferenceBalance) && FTMOReferenceBalance>0 &&
      FTMOStartUtcTime>0 && FTMOStartUtcTime<=TimeGMT()+60 &&
      AccountInfoInteger(ACCOUNT_LOGIN)==FTMOExpectedLogin &&
      AccountInfoString(ACCOUNT_SERVER)==FTMOExpectedServer &&
      AccountInfoString(ACCOUNT_CURRENCY)==FTMOExpectedCurrency &&
      AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
      _Symbol==FTMOExpectedSymbol && FTMOPhase>=1 && FTMOPhase<=3;
}

datetime FTMOLastSunday(const int year,const int month) {
   MqlDateTime t={};t.year=year;t.mon=month;t.day=31;t.hour=1;
   datetime d=StructToTime(t);TimeToStruct(d,t);return d-t.day_of_week*86400;
}
int FTMOPragueOffset(const datetime utc) {
   MqlDateTime t={};TimeToStruct(utc,t);
   return utc>=FTMOLastSunday(t.year,3) && utc<FTMOLastSunday(t.year,10)?7200:3600;
}
int FTMODay(const datetime utc) {
   MqlDateTime t={};
   if(FirmServerDay){int so=(int)MathRound((double)(TimeTradeServer()-TimeGMT())/900.0)*900;TimeToStruct(utc+so,t);return t.year*10000+t.mon*100+t.day;}   // Firm rules: broker server day
   TimeToStruct(utc+FTMOPragueOffset(utc),t);
   return t.year*10000+t.mon*100+t.day;
}
bool FTMOClock(int &offset,datetime &utc) {
   utc=TimeGMT();
   double delta=(double)(TimeTradeServer()-utc);
   offset=(int)MathRound(delta/900.0)*900;
   return utc>0 && MathAbs(delta-offset)<30 && MathAbs(offset)<=14*3600;
}
bool FTMOHas(const long value,const long &values[]) {
   for(int i=0;i<ArraySize(values);i++)if(values[i]==value)return true;
   return false;
}
void FTMOAppend(long &values[],const long value) {
   if(FTMOHas(value,values))return;
   int n=ArraySize(values);ArrayResize(values,n+1);values[n]=value;
}
bool FTMOLiveID(const long id) {
   for(int i=0;i<PositionsTotal();i++)
      if(PositionGetTicket(i)>0 && PositionGetInteger(POSITION_IDENTIFIER)==id)return true;
   return false;
}
double FTMODealNet(const ulong d) {
   return HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_COMMISSION)+
      HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_FEE);
}
bool FTMOLedger(double &anchor,int &ftmo_entries,int &losses,int &ftmo_days,const int offset,const datetime utc) {
   if(!HistorySelect(0,TimeTradeServer()+60))return false;
   int today=FTMODay(utc),start_day=FTMODay(FTMOStartUtcTime);
   if(today<start_day)return false;
   long opened[],closed[],trading_days[];
   double delta=0,cum=0,day_net=0,best=MathMax(0.0,FTMO1BestDaySeed),hwm=MathMax(FTMOReferenceBalance,FTMO1HighWaterSeed);int cur=-1,npd=0;
   for(int i=0;i<HistoryDealsTotal();i++) {
      ulong d=HistoryDealGetTicket(i);if(d==0)return false;
      int type=(int)HistoryDealGetInteger(d,DEAL_TYPE);
      datetime when=(datetime)HistoryDealGetInteger(d,DEAL_TIME)-offset;
      bool is_today=FTMODay(when)==today;
      bool deployed=when>=FTMOStartUtcTime;
      double net=FTMODealNet(d);
      if(!MathIsValidNumber(net))return false;
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) {
         // Any funding/withdrawal/adjustment after deployment invalidates the
         // frozen capital baseline. Fail closed across ALL dates, not just today.
         if(deployed && MathAbs(net)>0.001) {
            bool reward=FTMOAcceptWithdrawals && FTMOPhase==3 && type==DEAL_TYPE_BALANCE && net<0 && FTMOReferenceBalance+cum+net>=FTMOInitial()-0.01 &&
                        (StringLen(FTMORewardComment)==0 || StringFind(HistoryDealGetString(d,DEAL_COMMENT),FTMORewardComment)>=0);
            if(!reward){FTMOAlertOnce("FD"+IntegerToString((long)d),StringFormat("non-trade deal #%I64u %.2f (type %d, comment '%s') after the install is not a recognised reward withdrawal: NEW entries stopped. Check it, then reinstall with CONTINUE.",d,net,type,HistoryDealGetString(d,DEAL_COMMENT)));return false;}   // H3 2026-12-11
            if(cur>=0 && FTMODay(when)!=cur){hwm=MathMax(hwm,FTMOReferenceBalance+cum);best=MathMax(best,day_net);cur=FTMODay(when);day_net=0;}
            cum+=net;hwm=FTMOReferenceBalance+cum;   // reward paid out: FTMO resets the trailing max loss to the balance after the payout (not part of the daily P&L)
            continue;
         }
         // H1 2026-12-11: balance deals before the install (e.g. the account funding) are not trading P&L: not part of today's delta
         continue;
      }
      if(is_today)delta+=net;
      if(!deployed)continue;
      int dday=FTMODay(when);
      if(dday!=cur){if(cur>=0){hwm=MathMax(hwm,FTMOReferenceBalance+cum);best=MathMax(best,day_net);if(day_net>=FTMOInitial()*FirmProfitableDayPercent/100.0-1e-9)npd++;}cur=dday;day_net=0;}
      cum+=net;day_net+=net;
      long id=HistoryDealGetInteger(d,DEAL_POSITION_ID);
      int entry=(int)HistoryDealGetInteger(d,DEAL_ENTRY);
      if(entry==DEAL_ENTRY_IN || entry==DEAL_ENTRY_INOUT) {
         FTMOAppend(trading_days,(long)FTMODay(when));
         if(is_today)FTMOAppend(opened,id);
      }
      if(is_today && (entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY || entry==DEAL_ENTRY_INOUT))
         FTMOAppend(closed,id);
   }
   // The first day starts at the approved FLAT deployment balance, not at a
   // broker's historic deposit. Later days reconstruct the full day-start cash.
   if(cur>=0){best=MathMax(best,day_net);if(cur<today)hwm=MathMax(hwm,FTMOReferenceBalance+cum);}
   GlobalVariableSet(FTMOKey("HWM_"+IntegerToString(FTMOStartUtcTime)),hwm);ftmo1_best_day=best;
   if(cur>=0 && cur<today && day_net>=FTMOInitial()*FirmProfitableDayPercent/100.0-1e-9)npd++;   // Firm rules: the last finished day
   anchor=AccountInfoDouble(ACCOUNT_BALANCE)-delta;
   if(FirmDailyEquityBasis){string ek=FTMOKey("EQMID_"+IntegerToString(today));if(GlobalVariableCheck(ek))anchor=MathMax(anchor,GlobalVariableGet(ek));}   // Firm rules: higher of day-start balance / equity   // H1 2026-12-11: balance now minus today's trading P&L = the Prague-midnight balance, also on the install day
   ftmo_entries=ArraySize(opened);ftmo_days=ArraySize(trading_days);losses=0;firm_trading_days=ftmo_days;firm_profitable_days=npd;
   for(int j=0;j<ArraySize(closed);j++) {
      if(FTMOLiveID(closed[j]))continue;
      double net=0;
      for(int i=0;i<HistoryDealsTotal();i++) {
         ulong d=HistoryDealGetTicket(i);
         if(HistoryDealGetInteger(d,DEAL_POSITION_ID)==closed[j])net+=FTMODealNet(d);
      }
      if(!MathIsValidNumber(net))return false;
      if(net<-.005)losses++;
   }
   return MathIsValidNumber(anchor)&&anchor>0;
}
bool FTMOUnitRisk(const string symbol,const ENUM_ORDER_TYPE type,const double price,const double sl,double &risk) {
   if(sl<=0 || price<=0 || (type==ORDER_TYPE_BUY && sl>=price) ||
      (type==ORDER_TYPE_SELL && sl<=price))return false;
   double profit=0;
   if(!OrderCalcProfit(type,symbol,1.0,price,sl,profit) || !MathIsValidNumber(profit) || profit>=0)return false;
   risk=-profit;return risk>0;
}
double FTMOLotsDown(const double desired,const double step) {
   if(desired<=0 || step<=0)return 0;
   return NormalizeDouble(MathFloor(desired/step+1e-9)*step,8);
}
// Compatible execution policy for both CTrade preflight and direct deal requests.
// Preserve a supported caller policy; fall back only when that policy is invalid.
// RETURN is forbidden for Market Execution, including position-closing requests.
bool FTMOMarketFilling(const string symbol,ENUM_ORDER_TYPE_FILLING &filling) {
   long execution=0,flags=0;
   if(StringLen(symbol)==0 || !SymbolInfoInteger(symbol,SYMBOL_TRADE_EXEMODE,execution) ||
      !SymbolInfoInteger(symbol,SYMBOL_FILLING_MODE,flags))return false;
   bool request=execution==SYMBOL_TRADE_EXECUTION_REQUEST || execution==SYMBOL_TRADE_EXECUTION_INSTANT;
   if(!request && execution!=SYMBOL_TRADE_EXECUTION_MARKET && execution!=SYMBOL_TRADE_EXECUTION_EXCHANGE)return false;
   bool fok=(flags&SYMBOL_FILLING_FOK)==SYMBOL_FILLING_FOK;
   bool ioc=(flags&SYMBOL_FILLING_IOC)==SYMBOL_FILLING_IOC;
   if(filling==ORDER_FILLING_FOK && (request || fok))return true;
   if(filling==ORDER_FILLING_IOC && (request || ioc))return true;
   if(filling==ORDER_FILLING_RETURN && execution!=SYMBOL_TRADE_EXECUTION_MARKET)return true;
   if(fok || request){filling=ORDER_FILLING_FOK;return true;}
   if(ioc){filling=ORDER_FILLING_IOC;return true;}
   if(execution!=SYMBOL_TRADE_EXECUTION_MARKET){filling=ORDER_FILLING_RETURN;return true;}
   return false;
}
// Initial stop exposure is never released by a profitable trailing stop. Missing
// persistent state is reconstructed from the original filled order, never zero.
long ftmo_exclude_order=0;   // 2026-12-09: dry-run re-check of an existing stop order leaves its own risk out
bool ftmo_dry=false;
ENUM_ORDER_TYPE FTMOMarketType(const ENUM_ORDER_TYPE t){if(t==ORDER_TYPE_BUY_STOP || t==ORDER_TYPE_BUY_LIMIT || t==ORDER_TYPE_BUY_STOP_LIMIT)return ORDER_TYPE_BUY;if(t==ORDER_TYPE_SELL_STOP || t==ORDER_TYPE_SELL_LIMIT || t==ORDER_TYPE_SELL_STOP_LIMIT)return ORDER_TYPE_SELL;return t;}
bool FTMOGapBlocked(const string symbol){   // 2026-12-30 (gap_block.py)
   if(!FTMOGapBlock)return false;
   string k="CGB_"+symbol;
   return GlobalVariableCheck(k) && GlobalVariableGet(k)>(double)TimeCurrent();
}
bool FTMOFreeStop(const MqlTradeRequest &q){return FTMOAllowStopOrders && FTMOStopOrdersNoChecks && q.action==TRADE_ACTION_PENDING && q.position==0 && (q.type==ORDER_TYPE_BUY_STOP || q.type==ORDER_TYPE_SELL_STOP);}
bool FTMOExposure(const string symbol,double &total,double &same,double &reserve) {
   total=0;same=0;reserve=0;
   string pk_s[];double pk_b[],pk_x[];   // 2026-12-24: per symbol buy / sell pending risk of the FTMOOcoPairMagic pair
   for(int k=0;k<(FTMOPendingNoRisk?0:OrdersTotal());k++) {   // 2026-12-09: a STOP order with an SL is counted as open risk; 2026-12-30: FTMOPendingNoRisk = not counted until filled
      ulong o=OrderGetTicket(k);if(o==0)return false;
      if((long)o==ftmo_exclude_order)continue;
      ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
      ENUM_ORDER_TYPE omt=FTMOMarketType(ot);
      if((omt!=ORDER_TYPE_BUY && omt!=ORDER_TYPE_SELL) || OrderGetDouble(ORDER_SL)<=0)continue;   // 2026-12-09 owner: a pending order never blocks; without an SL it is not exposure until it fills
      string os=OrderGetString(ORDER_SYMBOL);double ov=OrderGetDouble(ORDER_VOLUME_CURRENT),ou=0;
      double opx=(ot==ORDER_TYPE_BUY_STOP_LIMIT || ot==ORDER_TYPE_SELL_STOP_LIMIT)?OrderGetDouble(ORDER_PRICE_STOPLIMIT):OrderGetDouble(ORDER_PRICE_OPEN);
      if(ov<=0 || !FTMOUnitRisk(os,omt,opx,OrderGetDouble(ORDER_SL),ou))continue;   // SL not on the loss side: no loss at the stop
      double ol=ou*ov;
      if((FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic2)) {   // 2026-12-24: only one side of the pair can fill
         int j=-1;for(int q=0;q<ArraySize(pk_s);q++)if(pk_s[q]==os){j=q;break;}
         if(j<0){j=ArraySize(pk_s);ArrayResize(pk_s,j+1);ArrayResize(pk_b,j+1);ArrayResize(pk_x,j+1);pk_s[j]=os;pk_b[j]=0;pk_x[j]=0;}
         if(omt==ORDER_TYPE_BUY)pk_b[j]+=ol;else pk_x[j]+=ol;
         continue;
      }
      total+=ol;if(os==symbol)same+=ol;reserve+=ol;   // exact loss at the stop
   }
   for(int q=0;q<ArraySize(pk_s);q++){double ol=MathMax(pk_b[q],pk_x[q]);total+=ol;if(pk_s[q]==symbol)same+=ol;reserve+=ol;}   // 2026-12-24: the pair counts once
   for(int i=0;i<PositionsTotal();i++) {
      ulong ticket=PositionGetTicket(i);if(ticket==0)return false;
      string s=PositionGetString(POSITION_SYMBOL);
      double sl=PositionGetDouble(POSITION_SL),volume=PositionGetDouble(POSITION_VOLUME);
      long id=PositionGetInteger(POSITION_IDENTIFIER);
      string key=FTMOKey("R_"+IntegerToString(id));
      double risk=0;
      if(GlobalVariableCheck(key))risk=GlobalVariableGet(key);
      if(risk<=0) {
         double original_sl=HistoryOrderSelect((ulong)id)?HistoryOrderGetDouble((ulong)id,ORDER_SL):0,unit=0;
         ENUM_ORDER_TYPE type=(ENUM_ORDER_TYPE)PositionGetInteger(POSITION_TYPE);
         if(!FTMOUnitRisk(s,type,PositionGetDouble(POSITION_PRICE_OPEN),original_sl,unit) &&   // 2026-12-09: manual trade, SL added after the fill
            !FTMOUnitRisk(s,type,PositionGetDouble(POSITION_PRICE_OPEN),PositionGetDouble(POSITION_SL),unit))unit=0;   // SL already in profit: no loss at the stop
         risk=unit*volume;GlobalVariableSet(key,risk);
      }
      if(sl<=0 || volume<=0 || !MathIsValidNumber(risk))return false;
      double at_stop=0;
      if(!OrderCalcProfit((ENUM_ORDER_TYPE)PositionGetInteger(POSITION_TYPE),s,volume,
                        PositionGetDouble(POSITION_PRICE_OPEN),sl,at_stop) || !MathIsValidNumber(at_stop))return false;
      double loss=MathMax(risk,MathMax(0,-at_stop));
      total+=loss;if(s==symbol)same+=loss;
      reserve+=loss+MathMax(0,-PositionGetDouble(POSITION_SWAP));   // 2026-12-09: exact loss at the stop
   }
   return true;
}
string ftmo_log_sym="";long ftmo_log_magic=0;double ftmo_log_vol=0;bool ftmo_log_on=false;   // 2026-12-24 owner: blocked-entry log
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
bool FTMOReject(MqlTradeResult &result,const string why) {
   FTMOLogEntry("BLOCKED",why);
   ZeroMemory(result);result.retcode=TRADE_RETCODE_REJECT;result.comment="FTMO 1-Step: "+why;
   FTMONote(why);
   if(!ftmo_dry && FTMOBlockWorthAlert(why))FTMOAlertOnce(StringFormat("B%d_%08X",FTMODay(TimeGMT()),FTMOHash(why)),"entries blocked: "+why);   // H6 2026-12-11
   return false;
}
int FTMOPriorityRank(const long magic) {   // 2026-12-30 P5: rank from FTMOPriorityRanks ("magic:rank,..."), -1000000 = not ranked
   string parts[];int n=StringSplit(FTMOPriorityRanks,',',parts);
   for(int i=0;i<n;i++){string kv[];if(StringSplit(parts[i],':',kv)==2 && StringToInteger(kv[0])==magic)return (int)StringToInteger(kv[1]);}
   return -1000000;
}
double FTMOPositionInitialRisk() {   // selected position: initial stop risk (money), the same value the exposure check uses
   long id=PositionGetInteger(POSITION_IDENTIFIER);string key=FTMOKey("R_"+IntegerToString(id));
   if(GlobalVariableCheck(key) && GlobalVariableGet(key)>0)return GlobalVariableGet(key);
   double original_sl=HistoryOrderSelect((ulong)id)?HistoryOrderGetDouble((ulong)id,ORDER_SL):0,unit=0;
   if(!FTMOUnitRisk(PositionGetString(POSITION_SYMBOL),(ENUM_ORDER_TYPE)PositionGetInteger(POSITION_TYPE),PositionGetDouble(POSITION_PRICE_OPEN),original_sl,unit))return 0;
   return unit*PositionGetDouble(POSITION_VOLUME);
}
ulong FTMOPriorityVictim(const int own) {   // lowest-ranked other-EA position below this rank with open profit >= FTMOPriorityMinR x its initial risk
   ulong best=0;int br=own;
   for(int i=0;i<PositionsTotal();i++) {
      ulong t=PositionGetTicket(i);if(t==0)continue;
      int rk=FTMOPriorityRank(PositionGetInteger(POSITION_MAGIC));if(rk<=-1000000 || rk>=own)continue;
      double ir=FTMOPositionInitialRisk();if(ir<=0)continue;
      if(PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP)<FTMOPriorityMinR*ir-1e-7)continue;
      if(best==0 || rk<br){best=t;br=rk;}
   }
   return best;
}
bool FTMOPriorityCloseOne(const ulong t,const long by_magic) {
   if(!PositionSelectByTicket(t))return false;
   MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_DEAL;q.position=t;q.symbol=PositionGetString(POSITION_SYMBOL);q.volume=PositionGetDouble(POSITION_VOLUME);
   q.magic=PositionGetInteger(POSITION_MAGIC);q.deviation=50;q.comment="priority close";MqlTick tk={};if(!SymbolInfoTick(q.symbol,tk))return false;
   if(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY){q.type=ORDER_TYPE_SELL;q.price=tk.bid;}else{q.type=ORDER_TYPE_BUY;q.price=tk.ask;}
   q.type_filling=ORDER_FILLING_IOC;if(!FTMOMarketFilling(q.symbol,q.type_filling))return false;
   double pr=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP),ir=FTMOPositionInitialRisk();long vm=(long)q.magic;string vs=q.symbol;
   bool ok=OrderSend(q,res) && (res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_DONE_PARTIAL);
   string msg=StringFormat("priority close: magic %I64d %s position #%I64u (+%.2f = %.2fR) closed to make room for magic %I64d: %s",vm,vs,t,pr,ir>0?pr/ir:0,by_magic,ok?"done":"FAILED "+IntegerToString(res.retcode));
   Print("Calyx guard: ",msg);FTMOLogEntry("PRIORITY CLOSE",msg);return ok;
}
double FTMOSymCapFor(const string sym){if(FTMOSymbolRiskMultiple<=0)return DBL_MAX;if(sym==FTMOExpectedSymbol)return FTMOSymbolRiskCap();return FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}
bool FTMORoomFor(const string sym,double &room) {   // 2026-12-30 pending rule: room left for one more entry on sym (pending orders not counted)
   int offset=0,e1=0,l1=0,d1=0;datetime utc=0;double anchor=0;
   if(!FTMOClock(offset,utc) || !FTMOLedger(anchor,e1,l1,d1,offset,utc))return false;
   double total=0,same=0,reserve=0;if(!FTMOExposure(sym,total,same,reserve))return false;
   double b0=MathMin(AccountInfoDouble(ACCOUNT_EQUITY),AccountInfoDouble(ACCOUNT_BALANCE)-reserve);
   room=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymCapFor(sym)-same,FTMODailyReserve()-(anchor-b0)));
   if(FTMO1FloorStop)room=MathMin(room,b0-FTMOEquityBuffer());
   return true;
}
bool FTMOPendingManaged(const long magic){return (FTMOOcoPairMagic>0 && magic==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && magic==FTMOOcoPairMagic2);}
void FTMOResizePendings(const long by_magic) {   // after a market entry: every breakout stop order must fit the room left (minimum lot floor)
   ulong tk[];int n=0;
   for(int k=0;k<OrdersTotal();k++){ulong o=OrderGetTicket(k);if(o==0)continue;if(!FTMOPendingManaged(OrderGetInteger(ORDER_MAGIC)))continue;ArrayResize(tk,n+1);tk[n++]=o;}
   for(int k=0;k<n;k++) {
      if(!OrderSelect(tk[k]))continue;
      string s=OrderGetString(ORDER_SYMBOL);ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);double sl=OrderGetDouble(ORDER_SL),px=OrderGetDouble(ORDER_PRICE_OPEN),vol=OrderGetDouble(ORDER_VOLUME_CURRENT),unit=0;
      if(sl<=0 || !FTMOUnitRisk(s,FTMOMarketType(ot),px,sl,unit) || unit<=0)continue;
      double room=0;if(!FTMORoomFor(s,room))continue;
      double st=SymbolInfoDouble(s,SYMBOL_VOLUME_STEP),mn=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),v2=FTMOLotsDown(MathMax(room,0)/unit,st);if(v2<mn)v2=mn;
      if(vol<=v2+1e-9)continue;
      MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_PENDING;q.symbol=s;q.type=ot;q.price=px;q.sl=sl;q.tp=OrderGetDouble(ORDER_TP);q.volume=v2;
      q.magic=(ulong)OrderGetInteger(ORDER_MAGIC);q.comment=OrderGetString(ORDER_COMMENT);q.type_time=(ENUM_ORDER_TYPE_TIME)OrderGetInteger(ORDER_TYPE_TIME);q.expiration=(datetime)OrderGetInteger(ORDER_TIME_EXPIRATION);
      q.type_filling=(ENUM_ORDER_TYPE_FILLING)OrderGetInteger(ORDER_TYPE_FILLING);
      MqlTradeRequest d={};MqlTradeResult dr={};d.action=TRADE_ACTION_REMOVE;d.order=tk[k];
      if(!OrderSend(d,dr) || dr.retcode!=TRADE_RETCODE_DONE){PrintFormat("Calyx guard: pending resize: could not delete #%I64u (%d)",tk[k],dr.retcode);continue;}
      bool dup=false;for(int j=0;j<OrdersTotal();j++){ulong o=OrderGetTicket(j);if(o>0 && OrderGetInteger(ORDER_MAGIC)==(long)q.magic && OrderGetString(ORDER_SYMBOL)==s && OrderGetInteger(ORDER_TYPE)==ot)dup=true;}
      bool ok=dup || (OrderSend(q,res) && (res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_PLACED));
      string msg=StringFormat("pending resize: %s magic %I64d %s %.2f -> %.2f lots (risk %.2f -> %.2f, room %.2f) after an entry by magic %I64d: %s",s,(long)q.magic,EnumToString(ot),vol,v2,unit*vol,unit*v2,room,by_magic,ok?"done":"PLACE FAILED "+IntegerToString(res.retcode));
      Print("Calyx guard: ",msg);FTMOLogEntry("PENDING RESIZED",msg);
   }
}
bool FTMOAdmit(MqlTradeRequest &r,MqlTradeResult &result) {
   bool stop_order=FTMOAllowStopOrders && r.action==TRADE_ACTION_PENDING && r.position==0 && (r.type==ORDER_TYPE_BUY_STOP || r.type==ORDER_TYPE_SELL_STOP);   // 2026-12-09
   if(!stop_order && (r.action!=TRADE_ACTION_DEAL || r.position!=0 ||
      (r.type!=ORDER_TYPE_BUY && r.type!=ORDER_TYPE_SELL)))return FTMOReject(result,"unsupported entry type");
   ENUM_ORDER_TYPE mt=FTMOMarketType(r.type);
   if(FTMOFreeStop(r)) {   // owner 2026-12-09: no guard checks; size = selected risk (FTMOAllocationBudget), below the broker minimum lot = the minimum lot
      double fu=0;if(!FTMOUnitRisk(r.symbol,mt,r.price,r.sl,fu))return FTMOReject(result,"missing/invalid SL");
      double fst=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_STEP),fmn=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),fmx=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MAX);
      double fv=FTMOLotsDown(MathMin(FTMOAllocationBudget()/fu,fmx),fst);
      if(FTMOPendingNoRisk){double froom=0;if(FTMORoomFor(r.symbol,froom))fv=MathMin(fv,FTMOLotsDown(MathMax(froom,0)/fu,fst));}   // 2026-12-30: fit the room left
      if(fv<fmn-1e-9)fv=fmn;
      r.volume=fv;PrintFormat("FTMO 1-Step: stop order without guard checks, %.2f lots, risk %.2f vs selected %.2f",fv,fu*fv,FTMOAllocationBudget());return true;
   }
   if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))return FTMOReject(result,"symbol/connection mismatch");
   MqlTick tick={};
   if(!SymbolInfoTick(r.symbol,tick) || tick.bid<=0 || tick.ask<=0 ||
      TimeTradeServer()-tick.time>30)return FTMOReject(result,"stale quote");
   double price=mt==ORDER_TYPE_BUY?tick.ask:tick.bid,unit=0;
   if(stop_order) {   // the level is the risk price; a level already passed is refused (the EA re-places on its next bar)
      if(r.price<=0 || (mt==ORDER_TYPE_BUY?r.price<=tick.ask:r.price>=tick.bid))return FTMOReject(result,"stop level already passed");
      price=r.price;
   }
   if(!FTMOUnitRisk(r.symbol,mt,price,r.sl,unit))return FTMOReject(result,"missing/invalid SL");
   double step=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_STEP);
   double volume=FTMOLotsDown(MathMin(r.volume,MathMin(FTMOAllocationBudget()/unit,
                  SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MAX))),step);
   double vmin=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),cap_used=FTMORiskCap();
   if(volume<vmin-1e-9) {   // 2026-11-25: broker minimum lot fallback; every other guard limit below still applies
      if(FTMOMinLotMaxMultiple<=0 || FTMOAllocationBudget()<=0 || vmin<=0 || r.volume<vmin-1e-9 || unit*vmin>FTMOMinLotMaxMultiple*FTMORiskCap()+1e-7)
         return FTMOReject(result,"minimum lot exceeds budget");
      volume=vmin;cap_used=FTMOMinLotMaxMultiple*FTMORiskCap();
      Print("Calyx guard: minimum lot ",DoubleToString(vmin,2)," used, risk ",DoubleToString(unit*vmin,2)," vs budget ",DoubleToString(FTMOAllocationBudget(),2));
   }
   double risk=unit*volume;
   if(risk>cap_used+1e-7)return FTMOReject(result,"risk rounding");
   int offset=0,ftmo_entries=0,losses=0,ftmo_days=0;datetime utc=0;double anchor=0;
   if(!FTMOClock(offset,utc) || !FTMOLedger(anchor,ftmo_entries,losses,ftmo_days,offset,utc))return FTMOReject(result,"clock/history/capital baseline unavailable");
   int day=FTMODay(utc);
   string breach=FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime)),daystop=FTMOKey("STOP_"+IntegerToString(day));
   double equity=AccountInfoDouble(ACCOUNT_EQUITY),balance=AccountInfoDouble(ACCOUNT_BALANCE);
   if(!MathIsValidNumber(equity) || !MathIsValidNumber(balance))return FTMOReject(result,"invalid account capital");
   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(breach,"FTMO floor or daily hard loss touched");
   if(equity<=anchor-FTMODailyReserve())FTMOLatch(daystop,"daily loss reserve reached");
   if(FirmDayLatchPercent>0 && equity<=anchor-FTMOInitial()*FirmDayLatchPercent/100.0)FTMOLatch(daystop,"firm day latch reached");
   if(GlobalVariableCheck(breach) || GlobalVariableCheck(daystop) || GlobalVariableCheck(FTMOKey("UNCERTAIN")))return FTMOReject(result,"latched loss stop: review required");
   if(GlobalVariableCheck(FTMOKey("TARGET_"+IntegerToString(FTMOStartUtcTime))))return FTMOReject(result,"target reached and closed: next phase / new account");
   if((FirmMaxEntriesPerDay>0 && ftmo_entries>=FirmMaxEntriesPerDay) || (FirmMaxLossesPerDay>0 && losses>=FirmMaxLossesPerDay))return FTMOReject(result,"daily entries/losses cap");
   double target=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0);
   if(FTMOPhase==1 && balance>=target && (!FirmBestDayRule || ftmo1_best_day<=0.5*(balance-FTMOInitial())+0.005) && FirmDaysMet())
      return FTMOReject(result,"1-Step target and best-day rule met; await review/new account");
   if(FTMO1BestDayCapPercent>0 && equity-anchor>=FTMOInitial()*FTMO1BestDayCapPercent/100.0)return FTMOReject(result,"best-day cap reached today");
   double total=0,same=0,reserve=0;
   if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");
   if(FTMOPriorityClose && !ftmo_dry && !stop_order) {   // 2026-12-30 owner (P5): free room by closing lower-ranked winners (>= FTMOPriorityMinR), lowest rank first
      int own=FTMOPriorityRank((long)r.magic);
      for(int pass=0;pass<12 && own>-1000000 && own>=FTMOPriorityTriggerMin;pass++) {
         double pb=MathMin(equity,balance-reserve);
         double proom=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymbolRiskCap()-same,FTMODailyReserve()-(anchor-pb)));
         if(FTMO1FloorStop)proom=MathMin(proom,pb-FTMOEquityBuffer());
         if(risk<=proom+1e-7)break;
         ulong vt=FTMOPriorityVictim(own);if(vt==0)break;
         if(!FTMOPriorityCloseOne(vt,(long)r.magic))break;
         Sleep(300);equity=AccountInfoDouble(ACCOUNT_EQUITY);balance=AccountInfoDouble(ACCOUNT_BALANCE);
         if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");
      }
   }
   if(FTMOShrinkToFit) {   // 2026-12-24 owner: open smaller to the room left under the caps instead of refusing (stop distance unchanged)
      double base0=MathMin(equity,balance-reserve);
      double room=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymbolRiskCap()-same,FTMODailyReserve()-(anchor-base0)));
      if(FTMO1FloorStop)room=MathMin(room,base0-FTMOEquityBuffer());
      if(risk>room+1e-7) {
         double v2=(room>0 && unit>0)?FTMOLotsDown(room/unit,step):0;
         if(v2<vmin-1e-9 || unit*v2<FTMORiskBase()*FTMOShrinkMinPercent/100.0-1e-7)return FTMOReject(result,"no room left under the risk caps (shrink)");
         PrintFormat("Calyx guard: entry shrunk to fit the risk caps, %.2f -> %.2f lots, risk %.2f -> %.2f",volume,v2,risk,unit*v2);
         FTMOLogEntry("SHRUNK",StringFormat("%.2f -> %.2f lots to fit the risk caps (risk %.2f -> %.2f)",volume,v2,risk,unit*v2));
         volume=v2;risk=unit*v2;
      }
   }
   if(total+risk>FTMOTotalRiskCap()+1e-7 || same+risk>FTMOSymbolRiskCap()+1e-7)return FTMOReject(result,"aggregate/symbol risk cap");
   double projected=MathMin(equity,balance-reserve)-risk;   // 2026-12-09 owner: exact loss if every stop is hit
   if((FTMO1FloorStop && projected<FTMOEquityBuffer()) || anchor-projected>FTMODailyReserve())return FTMOReject(result,"floating/reserved loss budget");
   double margin=0;
   if(!OrderCalcMargin(mt,r.symbol,volume,price,margin) || !MathIsValidNumber(margin) || margin<0 ||
      AccountInfoDouble(ACCOUNT_MARGIN)+margin>projected*.8 || margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE))return FTMOReject(result,"shared margin cap");
   string last=FTMOKey("ENTRY_WAIT");
   if(!ftmo_dry && GlobalVariableCheck(last) && TimeLocal()<GlobalVariableGet(last))return FTMOReject(result,"entry reconciliation wait");
   string ewk=FTMOKey("EW_"+IntegerToString((long)r.magic));
   if(!ftmo_dry && GlobalVariableCheck(ewk) && TimeLocal()<GlobalVariableGet(ewk))return FTMOReject(result,"entry retry wait (this EA)");   // H5 2026-12-11
   if(!ftmo_dry)GlobalVariableSet(last,(double)(TimeLocal()+3));
   r.volume=volume;if(!stop_order)r.price=price;return true;
}
bool FTMOOrderSend(const MqlTradeRequest &request,MqlTradeResult &result) {
   MqlTradeRequest r=request;
   CalyxApplyComment(r);   // CalyxComment 2026-12-20
   ftmo_log_sym=r.symbol;ftmo_log_magic=(long)r.magic;ftmo_log_vol=r.volume;ftmo_log_on=!(r.action==TRADE_ACTION_DEAL && r.position>0) && r.action!=TRADE_ACTION_SLTP && r.action!=TRADE_ACTION_REMOVE;   // 2026-12-24 blocked-entry log: entries only
   bool closing=(r.action==TRADE_ACTION_DEAL && r.position>0);
   bool protection=r.action==TRADE_ACTION_SLTP;
   bool removing=r.action==TRADE_ACTION_REMOVE;
   bool entry=!closing && !protection && !removing;
   if(entry && !FTMOAccountOK())return FTMOReject(result,"account/server/currency/symbol lock");   // H4 2026-12-11: closes / SL moves / removals are never blocked by the account check
   if(r.action==TRADE_ACTION_DEAL && !FTMOMarketFilling(r.symbol,r.type_filling))return FTMOReject(result,"unsupported broker filling policy");
   // H4 / H5 2026-12-11: retry the shared lock (entries up to 12 s, management 1.5 s); management goes ahead without it
   int lock=INVALID_HANDLE;uint lock_t0=GetTickCount();
   for(int lt=(entry?480:60);;lt--){lock=FileOpen(FTMOIdentity()+".lock",FILE_READ|FILE_WRITE|FILE_BIN|FILE_COMMON);if(lock!=INVALID_HANDLE || lt<=0)break;Sleep(25);}   // 2026-12-14: counted tries (12 s / 1.5 s), same in the tester and live
   if(lock==INVALID_HANDLE && entry)return FTMOReject(result,"portfolio busy");
   if(entry && !FTMOFreeStop(r)){string ew0=FTMOKey("ENTRY_WAIT");for(int wt=120;wt>0 && GlobalVariableCheck(ew0) && TimeLocal()<GlobalVariableGet(ew0);wt--)Sleep(100);}   // H5: wait out the 3 s reconciliation instead of dropping the entry
   int offset=0;datetime utc=0;
   if(!FTMOClock(offset,utc) && entry){FTMOUnlock(lock);return FTMOReject(result,"clock unavailable");}
   string counter=FTMOKey("REQ_"+IntegerToString(FTMODay(utc)));
   double requests=GlobalVariableCheck(counter)?GlobalVariableGet(counter):0;
   string retry=FTMOKey("W_"+IntegerToString((long)(r.position>0?r.position:r.order)));
   if(!entry && GlobalVariableCheck(retry) && TimeLocal()<GlobalVariableGet(retry)){FTMOUnlock(lock);return FTMOReject(result,"management retry cooldown");}
   if((entry && requests>=1400) || (protection && requests>=1700)){   // H4 2026-12-11: closes / removals never refused for the request budget
   FTMOUnlock(lock);return FTMOReject(result,"daily request budget");}
   if(protection) {
      if(!PositionSelectByTicket(r.position) || r.sl<=0){FTMOUnlock(lock);return FTMOReject(result,"cannot remove SL");}
      double old=PositionGetDouble(POSITION_SL);
      bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;
      if(old>0 && ((buy && r.sl<old) || (!buy && r.sl>old))){FTMOUnlock(lock);return FTMOReject(result,"cannot widen SL");}
   }
   if(entry && FTMOGapBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,"gap-trading window on "+r.symbol+" (<= 2 h before a market close of >= 2 h)");}   // 2026-12-30 gap_block.py
   if(entry && !FTMOFreeStop(r) && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,"news window on "+r.symbol);}
   if(entry && !FTMOFreeStop(r) && InpCalyxNoOpposite && CNO_OppositeOpen(r.symbol,CNO_Dir(r.type))){FTMOUnlock(lock);return FTMOReject(result,"no-opposite rule: opposite position open on "+r.symbol);}
   if(entry && !FTMOAdmit(r,result)){FTMOUnlock(lock);return false;}
   GlobalVariableSet(counter,requests+1);
   bool sent=OrderSend(r,result);
   if(entry && r.action==TRADE_ACTION_DEAL) {   // H5 2026-12-11: requote / price change: re-send up to 3 times within 10% of the stop distance
      double p0=r.price,band=0.10*MathAbs(r.price-r.sl);
      for(int a=0;a<3 && (result.retcode==TRADE_RETCODE_REQUOTE || result.retcode==TRADE_RETCODE_PRICE_CHANGED || result.retcode==TRADE_RETCODE_PRICE_OFF);a++) {
         Sleep(200);MqlTick t2={};if(!SymbolInfoTick(r.symbol,t2))break;
         double p2=FTMOMarketType(r.type)==ORDER_TYPE_BUY?t2.ask:t2.bid;if(MathAbs(p2-p0)>band)break;
         r.price=p2;ZeroMemory(result);sent=OrderSend(r,result);
      }
   }
   bool filled=sent && (result.retcode==TRADE_RETCODE_DONE || result.retcode==TRADE_RETCODE_DONE_PARTIAL ||
                        (r.action==TRADE_ACTION_PENDING && result.retcode==TRADE_RETCODE_PLACED));   // 2026-12-09: a placed stop order is a success, not an uncertain execution
   if(entry && filled) {
      long id=(long)result.order;
      if(result.deal>0 && HistoryDealSelect(result.deal))id=HistoryDealGetInteger(result.deal,DEAL_POSITION_ID);
      double unit=0;
      if(id>0 && FTMOUnitRisk(r.symbol,FTMOMarketType(r.type),r.action==TRADE_ACTION_PENDING?r.price:(result.price>0?result.price:r.price),r.sl,unit))GlobalVariableSet(FTMOKey("R_"+IntegerToString(id)),unit*result.volume);
      PrintFormat("FTMO 1-Step fill: %s %.3f lots; planned stop-risk cap %.2f %s. Gaps/costs may exceed it.",r.symbol,r.volume,FTMORiskCap(),FTMOExpectedCurrency);
      if(FTMOPendingNoRisk && r.action==TRADE_ACTION_DEAL){Sleep(200);FTMOResizePendings((long)r.magic);}   // 2026-12-30 owner: the new trade first, pending orders resized to the room left
   }
   if(!entry)GlobalVariableSet(retry,(double)(TimeLocal()+(filled?2:result.retcode==TRADE_RETCODE_MARKET_CLOSED?((closing||removing)?60:900):((closing||removing)?1:5))));   // H4 2026-12-11: was 60 s (900 s market closed) for every failure
   if(entry && !filled) {
      GlobalVariableSet(FTMOKey("EW_"+IntegerToString((long)r.magic)),(double)(TimeLocal()+5));GlobalVariableSet(FTMOKey("ENTRY_WAIT"),(double)TimeLocal());   // H5 2026-12-11: per EA, 5 s
      if(result.retcode==TRADE_RETCODE_TIMEOUT || result.retcode==TRADE_RETCODE_CONNECTION || (sent && result.retcode==TRADE_RETCODE_PLACED)) {
         GlobalVariableSet(FTMOKey("UNCERTAIN_AT"),(double)TimeLocal());GlobalVariableSet(FTMOKey("UNCERTAIN_MAGIC"),(double)r.magic);
         FTMOLatch(FTMOKey("UNCERTAIN"),"uncertain execution on "+r.symbol+"; resolved automatically from positions / history after 30 s");   // H7 2026-12-11
         Print("FTMO 1-Step: uncertain execution; NEW entries latched off. Reconcile orders/history before review.");
      }
   }
   FTMOUnlock(lock);return sent;
}
// 2026-12-09: dry run of every entry check on an existing own stop order (its own risk excluded); false = delete it
bool FTMOStopStillAdmitted(const ulong ticket) {
   if(FTMOGapBlock && OrderSelect(ticket) && FTMOGapBlocked(OrderGetString(ORDER_SYMBOL)))return false;   // 2026-12-30 gap_block.py: before the no-checks shortcut
   if(FTMOAllowStopOrders && FTMOStopOrdersNoChecks)return true;   // owner 2026-12-09: never deleted by the guard
   if(!FTMOAllowStopOrders || !FTMOAccountOK() || !OrderSelect(ticket))return false;
   MqlTradeRequest q={};MqlTradeResult res={};
   q.action=TRADE_ACTION_PENDING;q.symbol=OrderGetString(ORDER_SYMBOL);q.type=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
   q.volume=OrderGetDouble(ORDER_VOLUME_CURRENT);q.price=OrderGetDouble(ORDER_PRICE_OPEN);q.sl=OrderGetDouble(ORDER_SL);q.tp=OrderGetDouble(ORDER_TP);
   double held=q.volume;
   if(InpCalyxNewsBlock && CNO_NewsBlocked(q.symbol))return false;
   if(InpCalyxNoOpposite && CNO_OppositeOpen(q.symbol,CNO_Dir(q.type)))return false;
   ftmo_exclude_order=(long)ticket;ftmo_dry=true;
   bool ok=FTMOAdmit(q,res);
   ftmo_exclude_order=0;ftmo_dry=false;
   if(!ok)Print("FTMO 1-Step: stop order #",ticket," no longer admitted (",res.comment,"); deleting it");
   return ok && q.volume>=held-1e-9;
}
datetime ftmo_stop_del_try=0;
void FTMODeleteOwnStops(const string why) {
   if(TimeLocal()-ftmo_stop_del_try<5)return;
   ftmo_stop_del_try=TimeLocal();
   for(int k=OrdersTotal()-1;k>=0;k--) {
      ulong o=OrderGetTicket(k);if(o==0)continue;
      if(OrderGetString(ORDER_SYMBOL)!=_Symbol || OrderGetInteger(ORDER_MAGIC)!=FTMOStopOrderMagic)continue;
      ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);if(ot!=ORDER_TYPE_BUY_STOP && ot!=ORDER_TYPE_SELL_STOP)continue;
      MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_REMOVE;q.order=o;
      if(OrderSend(q,res))Print("FTMO 1-Step: deleted stop order #",o," (",why,")");
      else Print("FTMO 1-Step: could not delete stop order #",o," (",why,"), retcode ",res.retcode);
   }
}
// every tick on the stop-order chart (not throttled by the shared POLL key): latches, daily reserve and best-day cap
void FTMOStopTickCheck(const datetime utc) {
   bool own=false;
   for(int k=0;k<OrdersTotal() && !own;k++){ulong o=OrderGetTicket(k);if(o>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==FTMOStopOrderMagic)own=true;}
   if(!own)return;
   int day=FTMODay(utc);string anchorKey=FTMOKey("ANCHOR_"+IntegerToString(day));
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   if(GlobalVariableCheck(FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime))) || GlobalVariableCheck(FTMOKey("STOP_"+IntegerToString(day))) || GlobalVariableCheck(FTMOKey("UNCERTAIN"))){FTMODeleteOwnStops("latched loss stop / uncertain execution");return;}
   if(!GlobalVariableCheck(anchorKey))return;   // the throttled pulse has not stored today's anchor yet; the per-bar dry run still applies
   double anchor=GlobalVariableGet(anchorKey);
   if(equity<=anchor-FTMODailyReserve()){FTMODeleteOwnStops("daily reserve reached");return;}
   if(FTMO1BestDayCapPercent>0 && equity-anchor>=FTMOInitial()*FTMO1BestDayCapPercent/100.0)FTMODeleteOwnStops("best-day cap reached today");
}
int FTMOInit() {
   if(!FTMOAllocationValid())return INIT_PARAMETERS_INCORRECT;
   if(!FTMOAccountOK()){Print("FTMO 1-Step initialization blocked: account/server/currency/symbol/baseline lock or tester.");return INIT_FAILED;}
   PrintFormat("FTMO 1-Step armed: stop-risk cap %.2f %s; initial balance %.2f (firm size %.2f, floor %.2f); %s daily reset; floor %s; news per installer. Gaps/broker failures remain possible.",FTMORiskCap(),FTMOExpectedCurrency,FTMOReferenceBalance,FTMOInitial(),FTMOHardFloor(),FirmServerDay?"server":"Prague",FirmFloorStatic?"static":"EOD trailing");
   return INIT_SUCCEEDED;
}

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
// Observation never suppresses strategy management after the account is verified.
bool FTMOPulse() {
   if(!FTMOAccountOK())return true;   // H4 2026-12-11: trailing / break-even / time exits always run; entries are still refused in FTMOOrderSend
   int offset=0;datetime utc=0;
   if(!FTMOClock(offset,utc))return true;
   if(FTMOAllowStopOrders && !FTMOStopOrdersNoChecks && FTMOStopOrderMagic>0)FTMOStopTickCheck(utc);   // 2026-12-09
   string poll=FTMOKey("POLL");
   if(GlobalVariableCheck(poll) && TimeLocal()-GlobalVariableGet(poll)<1)return true;
   GlobalVariableSet(poll,(double)TimeLocal());
   int day=FTMODay(utc);
   double balance=AccountInfoDouble(ACCOUNT_BALANCE);
   string anchorKey=FTMOKey("ANCHOR_"+IntegerToString(day));
   if(!GlobalVariableCheck(anchorKey) || !GlobalVariableCheck(FTMOKey("BALANCE")) || GlobalVariableGet(FTMOKey("BALANCE"))!=balance) {
      double anchor=0;int count=0,loss=0,daycount=0;
      if(!FTMOLedger(anchor,count,loss,daycount,offset,utc))return true;
      GlobalVariableSet(anchorKey,anchor);GlobalVariableSet(FTMOKey("BALANCE"),balance);
   }
   double anchor=GlobalVariableGet(anchorKey),equity=AccountInfoDouble(ACCOUNT_EQUITY);
   if(FirmDailyEquityBasis){string ek=FTMOKey("EQMID_"+IntegerToString(day));if(!GlobalVariableCheck(ek)){GlobalVariableSet(ek,equity);if(equity>anchor){anchor=equity;GlobalVariableSet(anchorKey,anchor);}}}   // Firm rules: first pulse of the day
   if(FirmDayLatchPercent>0 && equity<=anchor-FTMOInitial()*FirmDayLatchPercent/100.0)FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"firm day latch reached");
   if(FirmHardDayClosePercent>0 && equity<=anchor-FTMOInitial()*FirmHardDayClosePercent/100.0){FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"firm hard day stop");FirmCloseAll("hard day stop");}
   if(FirmCloseAtTarget && FTMOPhase==1 && equity>=FTMOInitial()*(1.0+FTMO1TargetPercent/100.0) && FirmDaysMet()){FTMOLatch(FTMOKey("TARGET_"+IntegerToString(FTMOStartUtcTime)),"target reached: closing all");FirmCloseAll("target reached");}
   if(equity<=FTMOHardFloor() || equity<=anchor-FTMODailyHardLoss())FTMOLatch(FTMOKey("BREACHED_"+IntegerToString(FTMOStartUtcTime)),"FTMO floor or daily hard loss touched");
   if(equity<=anchor-FTMODailyReserve())FTMOLatch(FTMOKey("STOP_"+IntegerToString(day)),"daily loss reserve reached");
   // H7 2026-12-11: an UNCERTAIN execution is resolved from positions / orders / history after 30 s with the terminal connected.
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
   return true;
}
#endif
