//+------------------------------------------------------------------+
//| Calyx Range Breakout (2026-11-27)                                |
//| Clean-room rebuild of version F of the BM Trading Range Breakout |
//| replication (RULES.md Addendum 5/7). Rules inferred from the     |
//| original EX5's trades; no original source code was used.         |
//|  - range = high / low of M1 bars in [start, end) (server time)    |
//|  - buy stop at range high, sell stop at range low                 |
//|  - stop = StopPct % of the range edge, no target, no trailing     |
//|  - first breakout only: the opposite order is deleted on a fill   |
//|  - close positions + delete orders at the close time              |
//|  - lots = risk / loss per lot at the stop, rounded DOWN           |
//|  - optional ADX filter evaluated once at the range end            |
//+------------------------------------------------------------------+
#property copyright "Calyx research"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpStartHour   = 3;     // range start hour (server)
input int    InpStartMin    = 5;
input int    InpEndHour     = 6;     // range end hour (server)
input int    InpEndMin      = 5;
input int    InpCloseHour   = 18;    // close positions + delete orders
input int    InpCloseMin    = 55;
input double InpStopPct     = 1.0;   // stop distance, % of the range edge
input int    InpRiskMode    = 0;     // 0 = fixed money, 1 = % of balance
input double InpRiskMoney   = 500.0;
input double InpRiskPercent = 1.0;
input int    InpMaxTrades   = 1;     // entries per day (1 = first breakout only)
input int    InpAdxMode     = 0;     // 0 off, 1 ADX >= min, 2 ADX < max, 3 DI direction only, 4 ADX >= min AND DI direction
input ENUM_TIMEFRAMES InpAdxTF = PERIOD_H1;
input int    InpAdxPeriod   = 14;
input double InpAdxMin      = 25.0;
input double InpAdxMax      = 25.0;
input long   InpMagic       = 2611270;

CTrade g_trade;
int    g_adx = INVALID_HANDLE;
int    g_day = -1;          // day-of-year of the last processed range
bool   g_rangeDone = false;
int    g_entries = 0;

int Mins(const datetime t){ MqlDateTime d; TimeToStruct(t,d); return d.hour*60+d.min; }
int DayKey(const datetime t){ MqlDateTime d; TimeToStruct(t,d); return d.year*1000+d.day_of_year; }
datetime DayStart(const datetime t){ MqlDateTime d; TimeToStruct(t,d); d.hour=0; d.min=0; d.sec=0; return StructToTime(d); }

int OnInit()
  {
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(50);
   if(InpAdxMode!=0)
     {
      g_adx=iADX(_Symbol,InpAdxTF,InpAdxPeriod);
      if(g_adx==INVALID_HANDLE){ Print("CRB adx handle failed"); return INIT_FAILED; }
     }
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r){ if(g_adx!=INVALID_HANDLE) IndicatorRelease(g_adx); }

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

int AdxSide()   // +1 buy only, -1 sell only, 0 both, 99 skip day
  {
   if(InpAdxMode==0) return 0;
   double a[1],p[1],m[1];
   if(CopyBuffer(g_adx,0,1,1,a)!=1 || CopyBuffer(g_adx,1,1,1,p)!=1 || CopyBuffer(g_adx,2,1,1,m)!=1) return 99;
   int dir = p[0]>m[0] ? 1 : (p[0]<m[0] ? -1 : 99);
   switch(InpAdxMode)
     {
      case 1: return a[0]>=InpAdxMin ? 0 : 99;
      case 2: return a[0]< InpAdxMax ? 0 : 99;
      case 3: return dir;
      case 4: return a[0]>=InpAdxMin ? dir : 99;
     }
   return 0;
  }

void CloseAll()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     { ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); }
   DeleteOrders();
  }

void DeleteOrders()
  {
   for(int i=OrdersTotal()-1;i>=0;i--)
     { ulong t=OrderGetTicket(i); if(t>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==InpMagic) g_trade.OrderDelete(t); }
  }

bool HasPosition()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     { ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return true; }
   return false;
  }

void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD || tr.symbol!=_Symbol) return;
   if(!HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal,DEAL_MAGIC)!=InpMagic || HistoryDealGetInteger(tr.deal,DEAL_ENTRY)!=DEAL_ENTRY_IN) return;
   g_entries++;
   if(g_entries>=InpMaxTrades) DeleteOrders();
  }

void OnTick()
  {
   datetime now=TimeCurrent(); int m=Mins(now);
   int startM=InpStartHour*60+InpStartMin, endM=InpEndHour*60+InpEndMin, closeM=InpCloseHour*60+InpCloseMin;
   if(m>=closeM){ CloseAll(); return; }
   int key=DayKey(now);
   if(key!=g_day){ g_day=key; g_rangeDone=false; g_entries=0; }
   if(g_rangeDone || m<endM) return;
   g_rangeDone=true;

   datetime d0=DayStart(now), a=d0+startM*60, b=d0+endM*60;
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,a,b-1,r);
   if(n<=0) return;
   double hi=-DBL_MAX, lo=DBL_MAX;
   for(int i=0;i<n;i++){ if(r[i].time<a || r[i].time>=b) continue; hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); }
   if(hi<=lo) return;
   int side=AdxSide(); if(side==99) return;
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   datetime exp=d0+closeM*60;
   if(side>=0 && ask<hi)
     {
      double e=NormalizeDouble(hi,dg), sl=NormalizeDouble(hi*(1.0-InpStopPct/100.0),dg), v=Lots(ORDER_TYPE_BUY_STOP,e,sl);
      if(v>0 && !g_trade.BuyStop(v,e,_Symbol,sl,0.0,ORDER_TIME_GTC,exp,"CRB buy")) PrintFormat("CRB buy stop failed %d",g_trade.ResultRetcode());
     }
   if(side<=0 && bid>lo)
     {
      double e=NormalizeDouble(lo,dg), sl=NormalizeDouble(lo*(1.0+InpStopPct/100.0),dg), v=Lots(ORDER_TYPE_SELL_STOP,e,sl);
      if(v>0 && !g_trade.SellStop(v,e,_Symbol,sl,0.0,ORDER_TIME_GTC,exp,"CRB sell")) PrintFormat("CRB sell stop failed %d",g_trade.ResultRetcode());
     }
  }
