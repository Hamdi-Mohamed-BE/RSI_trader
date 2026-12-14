// FOMC Gold Presser EA (2026-12-15). MT5 port of the XAU News Rebuild Raw 2026-12-09 S4 "PRESSER" rules (RULES.md, frozen 2026-12-09):
//   FOMC days with a press conference, statement 14:00 New York.
//   A  = mean M1 true range (bid) of 12:00-13:59 New York (the 120 minutes before the statement).
//   Q0 = bid at 14:30 New York (= open of the 14:30 M1 bar). At 14:50 New York: q = last bid before 14:50 (= close of the 14:49 M1 bar) - Q0.
//   If |q| >= 3A: market entry in the direction of q. Stop = opposite extreme of 14:30-14:50 (bid), at least 2A from the fill. Target 2R. Time exit 16:00 New York.
//   One trade per meeting, no re-entry / trail / break-even.
// Decision from closed M1 bars (identical to the tick rules and safe after a restart). Entries only in the first 5 minutes after 14:50 New York.
// Clock: tester = InpServerUtcOffsetHours (0 for Exness); live = the broker clock (TimeTradeServer - TimeGMT).
#property copyright "Calyx research"
#property version   "1.00"
#include "CNO_Trade.mqh"
#include "FomcDates.mqh"

input double InpRiskPercent=0.5;          // % of balance risked to the stop
input long   InpMagic=26121501;
input int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock
input double InpThresholdA=3.0;           // |move 14:30 -> 14:50| >= x A
input double InpMinStopA=2.0;             // stop at least x A from the fill
input double InpTargetR=2.0;
input int    InpDecisionMinute=50;        // minutes after 14:00 New York (50 = 14:50)
input int    InpExitMinute=120;           // minutes after 14:00 New York (120 = 16:00)
input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks

CTrade trade;
int g_done=0;   // YYYYMMDD of the last meeting handled

int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }
datetime ToUTC(const datetime server){ return server-SrvOffSec(); }
datetime FromUTC(const datetime utc){ return utc+SrvOffSec(); }
int NthSunday(const int y,const int m,const int n)
  {
   MqlDateTime s; ZeroMemory(s); s.year=y; s.mon=m; s.day=1; datetime t=StructToTime(s); TimeToStruct(t,s);
   int first=1+(7-s.day_of_week)%7; return first+7*(n-1);
  }
datetime MkUTC(const int y,const int m,const int d,const int h,const int mi=0){ MqlDateTime s; ZeroMemory(s); s.year=y; s.mon=m; s.day=d; s.hour=h; s.min=mi; return StructToTime(s); }
int NewYorkOffset(const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc,p);
   datetime a=MkUTC(p.year,3,NthSunday(p.year,3,2),7), b=MkUTC(p.year,11,NthSunday(p.year,11,1),6);
   return (utc>=a && utc<b) ? -4*3600 : -5*3600;
  }
int Key(const MqlDateTime &s){ return s.year*10000+s.mon*100+s.day; }
bool IsFomc(const int key){ int lo=0,hi=ArraySize(g_fomc)-1; while(lo<=hi){ int m=(lo+hi)/2; if(g_fomc[m]==key) return true; if(g_fomc[m]<key) lo=m+1; else hi=m-1; } return false; }

double FomcRiskMoney(){ return UR_RiskBudget(); }   // Best 1-Step no guard: installer budget
double Lots(const ENUM_ORDER_TYPE type,const double entry,const double sl)
  {
   double loss=0.0; if(!OrderCalcProfit(type,_Symbol,1.0,entry,sl,loss) || loss>=0.0) return 0.0;
   double money=FomcRiskMoney();
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(money/(-loss)/step+1e-9)*step; if(v<mn-1e-12) return 0.0; return MathMin(v,mx);
  }
bool MyPosition(ulong &ticket)
  {
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ ticket=t; return true; } }
   return false;
  }
bool TakenOn(const int key)   // restart-safe: an entry deal of this EA on this New York date
  {
   if(!HistorySelect(TimeCurrent()-2*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      datetime u=ToUTC((datetime)HistoryDealGetInteger(d,DEAL_TIME)); MqlDateTime x; TimeToStruct(u+NewYorkOffset(u),x); if(Key(x)==key) return true;
     }
   return false;
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(100);
   MqlDateTime n; TimeToStruct(TimeCurrent(),n);
   if(Key(n)>g_fomc[ArraySize(g_fomc)-1]) Print("FOMC Gold: the date table ends ",g_fomc[ArraySize(g_fomc)-1],", no more trades; update FomcDates.mqh");
   PrintFormat("FOMC Gold init: %d meeting days, last %d, risk %.2f%%",ArraySize(g_fomc),g_fomc[ArraySize(g_fomc)-1],InpRiskPercent);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime utc=ToUTC(TimeCurrent()); int off=NewYorkOffset(utc); MqlDateTime ny; TimeToStruct(utc+off,ny); int key=Key(ny);
   datetime rel=MkUTC(ny.year,ny.mon,ny.day,14)-off;   // 14:00 New York in UTC
   ulong pos=0;
   if(MyPosition(pos))
     {
      datetime ou=ToUTC((datetime)PositionGetInteger(POSITION_TIME)); MqlDateTime o; TimeToStruct(ou+NewYorkOffset(ou),o);
      if(Key(o)!=key || utc>=rel+InpExitMinute*60) trade.PositionClose(pos);   // time exit 16:00 New York (or any later day)
      return;
     }
   if(!IsFomc(key) || key==g_done) return;
   datetime dec=rel+InpDecisionMinute*60;
   if(utc<dec || utc>=dec+300) return;
   g_done=key;
   if(TakenOn(key)) return;
   // A: mean M1 true range of 12:00-13:59 New York (bid bars)
   MqlRates pre[]; int n=CopyRates(_Symbol,PERIOD_M1,FromUTC(rel-121*60),FromUTC(rel-60),pre);
   if(n<60){ PrintFormat("FOMC Gold %d: only %d pre-release M1 bars, skip",key,n); return; }
   double sum=0; int k=0;
   for(int i=0;i<n;i++)
     {
      if(pre[i].time<FromUTC(rel-120*60)) continue;
      double pc=(i>0 ? pre[i-1].close : pre[i].open);
      sum+=MathMax(pre[i].high,pc)-MathMin(pre[i].low,pc); k++;
     }
   if(k<60){ PrintFormat("FOMC Gold %d: only %d bars in the A window, skip",key,k); return; }
   double A=sum/k;
   // 14:30-14:49 New York M1 bars: Q0 = first open, q = last close, extremes
   MqlRates w[]; int m=CopyRates(_Symbol,PERIOD_M1,FromUTC(rel+30*60),FromUTC(dec-60),w);
   if(m<10){ PrintFormat("FOMC Gold %d: only %d bars 14:30-14:49, skip",key,m); return; }
   double q0=w[0].open, c=w[m-1].close, hi=w[0].high, lo=w[0].low;
   for(int i=1;i<m;i++){ hi=MathMax(hi,w[i].high); lo=MathMin(lo,w[i].low); }
   double q=c-q0;
   if(MathAbs(q)<InpThresholdA*A){ PrintFormat("FOMC Gold %d: move %.2f < %.1f A (A %.3f), no trade",key,q,InpThresholdA,A); return; }
   int side=(q>0 ? 1 : -1);
   double px=(side>0 ? SymbolInfoDouble(_Symbol,SYMBOL_ASK) : SymbolInfoDouble(_Symbol,SYMBOL_BID));
   double opp=(side>0 ? lo : hi);
   double stop=(side*(px-opp)>=InpMinStopA*A ? opp : px-side*InpMinStopA*A);
   double dist=MathAbs(px-stop); double tp=px+side*InpTargetR*dist;
   stop=NormalizeDouble(stop,_Digits); tp=NormalizeDouble(tp,_Digits);
   double v=Lots(side>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,px,stop);
   if(v<=0){ PrintFormat("FOMC Gold %d: size below the minimum lot, skip",key); return; }
   string cmt=StringFormat("FOMC %d %.1fA",key,q/A);
   bool ok=(side>0 ? trade.Buy(v,_Symbol,0.0,stop,tp,cmt) : trade.Sell(v,_Symbol,0.0,stop,tp,cmt));
   if(!ok) g_done=0;   // retry on the next tick inside the 5-minute window
   PrintFormat("FOMC Gold %d: %s %.2f lots move %.2f (%.1f A, A %.3f) stop %.2f tp %.2f %s",key,side>0?"BUY":"SELL",v,q,q/A,A,stop,tp,ok?"sent":"FAILED");
  }
