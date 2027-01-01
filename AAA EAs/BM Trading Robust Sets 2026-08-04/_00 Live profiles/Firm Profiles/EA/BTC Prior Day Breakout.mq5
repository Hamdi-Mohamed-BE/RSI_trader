// BTC prior-day high breakout, long only (Firm Profiles 2026-12-31, Best Plus 16 FTMO 2-Step: replaces the BTC Gold Breakout chart).
// Rule (BTC Day Trade Search 2026-12-31 idea C, long-only version = native LONG run): Mon-Fri UTC, from 00:00 to InpLastEntryH UTC buy when the ask reaches the
// previous UTC day's high: a real BUY STOP at that high (as the tested research EA; a market order at the break filled ~11 bps worse in the tester and lost the edge),
// a market buy if the ask is already above it; stop = the previous day's midpoint; no target; unfilled order deleted at InpLastEntryH; close at InpExitH UTC.
// One entry per UTC day (from the deal history, restart-safe). Risk InpRiskPercent of the balance to the stop (lots rounded DOWN, broker minimum if below).
// UTC days are built from H1 bars and the broker clock (tester: InpServerUtcOffsetHours).
#property strict
#property description "BTC prior-day high breakout (long only), midpoint stop, out 23:00 UTC. Firm Profiles build 2026-12-31."
#include <Trade/Trade.mqh>
input int    InpSide=1;                    // 1 long only (as built); 0 both, -1 short only (research)
input int    InpLastEntryH=20;             // entries 00:00 -> this UTC hour
input int    InpExitH=23;                  // close at this UTC hour of the entry day
input double InpRiskPercent=0.5;
input int    InpServerUtcOffsetHours=0;    // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks
input long   InpMagic=26123103;
CTrade g_t; long g_rangeDay=-1; double g_hi=0, g_lo=0; datetime g_lastTry=0; long g_doneDay=-1;

int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }
bool Has(ulong &tk){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; return true; } } return false; }
bool TakenToday(long day)
  {
   if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      if((long)(((datetime)HistoryDealGetInteger(d,DEAL_TIME)-SrvOffSec())/86400)==day) return true;
     }
   return false;
  }
bool Range(long day)
  {
   if(g_rangeDay==day) return g_hi>g_lo;
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_H1,0,72,r); if(n<=0) return false;
   int off=SrvOffSec(), k=0; double hi=-DBL_MAX, lo=DBL_MAX;
   for(int i=0;i<n;i++){ long d=(long)((r[i].time-off)/86400); if(d!=day-1) continue; hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); k++; }
   if(k<1) return false;                                   // no bar on the previous UTC day (as the research EA: any bars of that day)
   g_rangeDay=day; g_hi=hi; g_lo=lo; return hi>lo;
  }
double Lots(double entry,double sl)
  {
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE_LOSS), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(tv<=0) tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE); if(tv<=0||ts<=0||st<=0) return 0;
   double perLot=MathAbs(entry-sl)/ts*tv, money=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0, v=MathFloor(money/perLot/st)*st; if(v<mn) v=mn; return MathMin(v,mx);
  }
bool MyOrder(ulong &tk,long &setDay){ for(int i=OrdersTotal()-1;i>=0;i--){ ulong k=OrderGetTicket(i); if(k && OrderSelect(k) && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol){ tk=k; setDay=(long)(((datetime)OrderGetInteger(ORDER_TIME_SETUP)-SrvOffSec())/86400); return true; } } return false; }
void DelOrders(){ ulong tk; long sd; int guard=0; while(MyOrder(tk,sd) && guard++<5){ if(!g_t.OrderDelete(tk)) { PrintFormat("BTC PDH: delete failed %u",g_t.ResultRetcode()); break; } } }
int OnInit(){ if(InpRiskPercent<=0||InpExitH<=InpLastEntryH-1||InpExitH>24) return INIT_PARAMETERS_INCORRECT; g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_t.SetDeviationInPoints(100000); return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime utc=TimeCurrent()-SrvOffSec(); long day=(long)(utc/86400); int h=(int)((utc%86400)/3600);
   ulong tk=0, ot=0; long od=-1;
   if(Has(tk))
     {
      if(MyOrder(ot,od)) DelOrders();
      datetime opu=(datetime)PositionGetInteger(POSITION_TIME)-SrvOffSec(); datetime out=(datetime)((long)(opu/86400)*86400+InpExitH*3600);
      if(utc>=out && TimeCurrent()-g_lastTry>=2){ g_lastTry=TimeCurrent(); if(!g_t.PositionClose(tk)) PrintFormat("BTC PDH: close failed %u, retrying",g_t.ResultRetcode()); }
      return;
     }
   MqlDateTime s; TimeToStruct(utc,s); bool live=!(s.day_of_week==0 || s.day_of_week==6 || h>=InpLastEntryH || g_doneDay==day);
   bool hasOrder=MyOrder(ot,od);
   if(hasOrder && (!live || od!=day)){ DelOrders(); return; }   // stale (earlier day) or entry window over
   if(!live || hasOrder) return;
   if(!Range(day)) return;
   if(TimeCurrent()-g_lastTry<2) return; g_lastTry=TimeCurrent();
   if(TakenToday(day)){ g_doneDay=day; return; }
   MqlTick q; if(!SymbolInfoTick(_Symbol,q)) return;
   double mid=NormalizeDouble((g_hi+g_lo)/2,_Digits); bool ok=false;
   if(InpSide>=0)
     {
      double lvl=NormalizeDouble(g_hi,_Digits); long stl=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
      if(q.ask>=lvl-stl*_Point){ double v=Lots(q.ask,mid); if(v<=0) return; ok=g_t.Buy(NormalizeDouble(v,8),_Symbol,0,mid,0,"BTC Prior Day Breakout"); if(ok && g_t.ResultRetcode()==TRADE_RETCODE_DONE) g_doneDay=day; }
      else { double v=Lots(lvl,mid); if(v<=0) return; ok=g_t.BuyStop(NormalizeDouble(v,8),lvl,_Symbol,mid,0,ORDER_TIME_GTC,0,"BTC Prior Day Breakout"); }
     }
   else
     {
      double lvl=NormalizeDouble(g_lo,_Digits); long stl=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
      if(q.bid<=lvl+stl*_Point){ double v=Lots(q.bid,mid); if(v<=0) return; ok=g_t.Sell(NormalizeDouble(v,8),_Symbol,0,mid,0,"BTC Prior Day Breakout"); if(ok && g_t.ResultRetcode()==TRADE_RETCODE_DONE) g_doneDay=day; }
      else { double v=Lots(lvl,mid); if(v<=0) return; ok=g_t.SellStop(NormalizeDouble(v,8),lvl,_Symbol,mid,0,ORDER_TIME_GTC,0,"BTC Prior Day Breakout"); }
     }
   if(!ok) PrintFormat("BTC PDH: order failed %u, retrying",g_t.ResultRetcode());
  }
