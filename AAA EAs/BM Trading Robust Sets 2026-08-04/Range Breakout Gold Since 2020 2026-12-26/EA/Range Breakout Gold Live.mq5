//+------------------------------------------------------------------+
//| Range Breakout Gold - live source (2026-12-26)                    |
//| = Calyx Range Breakout CRB (clean-room rebuild of the BM Trading  |
//|   Range Breakout, version F: first breakout only, no target,      |
//|   stop 1% of the range edge, close 18:55 EET), ADX filter removed |
//|   (CRB = ADX off). Owner 2026-12-26: "swap it with EMA3".         |
//| Live edits (InpClockMode=0 + InpVirtualStop=false = the research  |
//| EA trade for trade):                                              |
//|  (1) InpClockMode 1 = the EET clock the study used: UTC+3 while   |
//|      US daylight saving (2nd Sun Mar - 1st Sun Nov), else UTC+2.  |
//|      Server offset live = TimeTradeServer - TimeGMT; tester =     |
//|      InpServerUtcOffsetHours (Exness / .exm1 tester = UTC).       |
//|      On FTMO (server already UTC+2/+3 by US DST) the shift is 0.  |
//|  (2) InpVirtualStop true (guarded build): the two levels are held |
//|      in the EA and the entry is a market order when price crosses |
//|      (the guard checks every entry); false = real buy stop + sell |
//|      stop orders (research, no-guard build).                      |
//|  (3) restart-safe: today's entries are counted from the deal      |
//|      history, own orders already placed are kept; live only: a    |
//|      range already broken while the EA was off is not traded late.|
//|  (4) virtual entry refused -> retried every 5 s for 10 minutes,   |
//|      then the day is skipped.                                     |
//+------------------------------------------------------------------+
#property copyright "Calyx research"
#property version   "1.10"
#property strict
#include <Trade/Trade.mqh>

input int    InpStartHour   = 3;     // range start hour (clock below)
input int    InpStartMin    = 5;
input int    InpEndHour     = 6;     // range end hour
input int    InpEndMin      = 5;
input int    InpCloseHour   = 18;    // close positions + delete orders
input int    InpCloseMin    = 55;
input double InpStopPct     = 1.0;   // stop distance, % of the range edge
input int    InpRiskMode    = 1;     // 0 = fixed money, 1 = % of balance
input double InpRiskMoney   = 500.0;
input double InpRiskPercent = 0.5;
input int    InpMaxTrades   = 1;     // entries per day (1 = first breakout only)
input int    InpClockMode   = 1;     // 0 = server clock (research runs), 1 = EET as tested (UTC+3 during US DST, else UTC+2)
input int    InpServerUtcOffsetHours = 0;   // tester only; live uses the broker clock
input bool   InpVirtualStop = false; // true = market entry at the break (guarded build)
input long   InpMagic       = 26122601;
input bool   InpAdaptivePortfolioControls = false;   // unused, kept for the installer preset checks

CTrade g_trade;
int    g_day = -1;
bool   g_rangeDone = false;
int    g_entries = 0;
double g_hi = 0.0, g_lo = 0.0;
bool   g_armB = false, g_armS = false;
datetime g_failT = 0, g_lastTry = 0;

bool Live() { return !(bool)MQLInfoInteger(MQL_TESTER); }
int Mins(const datetime t){ MqlDateTime d; TimeToStruct(t,d); return d.hour*60+d.min; }
int DayKey(const datetime t){ MqlDateTime d; TimeToStruct(t,d); return d.year*1000+d.day_of_year; }
datetime DayStart(const datetime t){ MqlDateTime d; TimeToStruct(t,d); d.hour=0; d.min=0; d.sec=0; return StructToTime(d); }

int SrvOff()
  {
   if(!Live()) return InpServerUtcOffsetHours*3600;
   datetime s=TimeTradeServer(), u=TimeGMT(); if(s<=0 || u<=0) return InpServerUtcOffsetHours*3600;
   return (int)MathRound((double)(s-u)/1800.0)*1800;
  }

int FirstSunday(const int y,const int mon)
  {
   MqlDateTime d; d.year=y; d.mon=mon; d.day=1; d.hour=0; d.min=0; d.sec=0; datetime t=StructToTime(d); TimeToStruct(t,d);
   return 1+(7-d.day_of_week)%7;
  }

bool UsDst(const datetime utc)   // by date, as the study's stitch (2nd Sunday of March .. 1st Sunday of November)
  {
   MqlDateTime d; TimeToStruct(utc,d); int md=d.mon*100+d.day;
   int s2=300+FirstSunday(d.year,3)+7, s1=1100+FirstSunday(d.year,11);
   return md>=s2 && md<s1;
  }

int ClockShift(const datetime srv)   // seconds to add to server time to get the strategy clock
  {
   if(InpClockMode==0) return 0;
   int off=SrvOff(); return (UsDst(srv-off)?3:2)*3600-off;
  }

int OnInit()
  {
   if(InpStopPct<=0 || InpMaxTrades<1 || (InpRiskMode==1 && InpRiskPercent<=0) || (InpRiskMode==0 && InpRiskMoney<=0)) return INIT_PARAMETERS_INCORRECT;
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(50);
   return INIT_SUCCEEDED;
  }

double Lots(const ENUM_ORDER_TYPE type,const double entry,const double sl)
  {
   double risk = InpRiskMode==1 ? AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0 : InpRiskMoney;
   double pl=0.0;
   if(!OrderCalcProfit(type==ORDER_TYPE_BUY_STOP?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,entry,sl,pl) || pl>=0.0) return 0.0;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), vmin=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), vmax=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(risk/(-pl)/step+1e-9)*step;
   if(v<vmin) v=vmin;
   if(v>vmax) v=vmax;
   return NormalizeDouble(v,2);
  }

void DeleteOrders()
  {
   for(int i=OrdersTotal()-1;i>=0;i--)
     { ulong t=OrderGetTicket(i); if(t>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==InpMagic) g_trade.OrderDelete(t); }
  }

void CloseAll()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     { ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); }
   DeleteOrders();
  }

bool HasPosition()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     { ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return true; }
   return false;
  }

int OwnOrders()
  {
   int n=0;
   for(int i=OrdersTotal()-1;i>=0;i--)
     { ulong t=OrderGetTicket(i); if(t>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==InpMagic) n++; }
   return n;
  }

int TodayEntries(const datetime dayStartSrv)   // (3) restart-safe count from the deal history
  {
   if(!HistorySelect(dayStartSrv,TimeCurrent()+60)) return 0;
   int n=0;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetString(d,DEAL_SYMBOL)==_Symbol && HistoryDealGetInteger(d,DEAL_MAGIC)==InpMagic && HistoryDealGetInteger(d,DEAL_ENTRY)==DEAL_ENTRY_IN) n++;
     }
   return n;
  }

void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD || tr.symbol!=_Symbol) return;
   if(!HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal,DEAL_MAGIC)!=InpMagic || HistoryDealGetInteger(tr.deal,DEAL_ENTRY)!=DEAL_ENTRY_IN) return;
   g_entries++; g_armB=false; g_armS=false;
   if(g_entries>=InpMaxTrades) DeleteOrders();
  }

void SetupRange(const datetime now,const int sh,const int startM,const int endM,const int closeM)
  {
   if(g_entries>=InpMaxTrades) return;
   if(!InpVirtualStop && OwnOrders()>0) return;   // (3) restart: today's orders are already placed
   datetime d0=DayStart(now+sh)-sh, a=d0+startM*60, b=d0+endM*60;
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,a,b-1,r);
   if(n<=0) return;
   double hi=-DBL_MAX, lo=DBL_MAX;
   for(int i=0;i<n;i++){ if(r[i].time<a || r[i].time>=b) continue; hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); }
   if(hi<=lo) return;
   if(Live() && now>b+300)
     {   // (3) live: the EA started late - skip the day if the range was already broken
      MqlRates q[]; int k=CopyRates(_Symbol,PERIOD_M1,b,now,q);
      for(int i=0;i<k;i++) if(q[i].high>=hi || q[i].low<=lo){ Print("Range Breakout Gold: the range was already broken while the EA was off - no trade today"); return; }
     }
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(InpVirtualStop){ g_hi=NormalizeDouble(hi,dg); g_lo=NormalizeDouble(lo,dg); g_armB=(ask<hi); g_armS=(bid>lo); g_failT=0; g_lastTry=0; return; }
   datetime exp=d0+closeM*60;
   if(ask<hi)
     {
      double e=NormalizeDouble(hi,dg), sl=NormalizeDouble(hi*(1.0-InpStopPct/100.0),dg), v=Lots(ORDER_TYPE_BUY_STOP,e,sl);
      if(v>0 && !g_trade.BuyStop(v,e,_Symbol,sl,0.0,ORDER_TIME_GTC,exp,"CRB buy")) PrintFormat("CRB buy stop failed %d",g_trade.ResultRetcode());
     }
   if(bid>lo)
     {
      double e=NormalizeDouble(lo,dg), sl=NormalizeDouble(lo*(1.0+InpStopPct/100.0),dg), v=Lots(ORDER_TYPE_SELL_STOP,e,sl);
      if(v>0 && !g_trade.SellStop(v,e,_Symbol,sl,0.0,ORDER_TIME_GTC,exp,"CRB sell")) PrintFormat("CRB sell stop failed %d",g_trade.ResultRetcode());
     }
  }

void VirtualEntry()   // (2) + (4)
  {
   if(g_entries>=InpMaxTrades || (!g_armB && !g_armS)) return;
   if(HasPosition()){ g_armB=false; g_armS=false; return; }
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return;
   int dir=0; if(g_armB && k.ask>=g_hi) dir=1; else if(g_armS && k.bid<=g_lo) dir=-1;
   if(dir==0) return;
   if(g_lastTry>0 && TimeCurrent()-g_lastTry<5) return;
   g_lastTry=TimeCurrent(); if(g_failT==0) g_failT=TimeCurrent();
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double lvl=(dir>0?g_hi:g_lo), sl=NormalizeDouble(dir>0?lvl*(1.0-InpStopPct/100.0):lvl*(1.0+InpStopPct/100.0),dg);
   if((dir>0 && k.bid<=sl) || (dir<0 && k.ask>=sl)){ g_armB=false; g_armS=false; Print("Range Breakout Gold: price already beyond the stop - no trade today"); return; }
   double v=Lots(dir>0?ORDER_TYPE_BUY_STOP:ORDER_TYPE_SELL_STOP,lvl,sl);
   bool ok=(v>0 && (dir>0 ? g_trade.Buy(v,_Symbol,0.0,sl,0.0,"CRB buy") : g_trade.Sell(v,_Symbol,0.0,sl,0.0,"CRB sell")));
   uint rc=g_trade.ResultRetcode();
   if(ok && (rc==TRADE_RETCODE_DONE || rc==TRADE_RETCODE_DONE_PARTIAL || rc==TRADE_RETCODE_PLACED)){ g_armB=false; g_armS=false; g_failT=0; return; }
   if(TimeCurrent()-g_failT>=600){ g_armB=false; g_armS=false; g_failT=0; Print("Range Breakout Gold: entry refused for 10 minutes - no trade today"); }
  }

void OnTick()
  {
   datetime now=TimeCurrent(); int sh=ClockShift(now); datetime c=now+sh; int m=Mins(c);
   int startM=InpStartHour*60+InpStartMin, endM=InpEndHour*60+InpEndMin, closeM=InpCloseHour*60+InpCloseMin;
   if(m>=closeM){ CloseAll(); g_armB=false; g_armS=false; return; }
   int key=DayKey(c);
   if(key!=g_day){ g_day=key; g_rangeDone=false; g_armB=false; g_armS=false; g_entries=TodayEntries(DayStart(c)-sh); }
   if(!g_rangeDone && m>=endM){ g_rangeDone=true; SetupRange(now,sh,startM,endM,closeM); }
   if(InpVirtualStop) VirtualEntry();
  }
