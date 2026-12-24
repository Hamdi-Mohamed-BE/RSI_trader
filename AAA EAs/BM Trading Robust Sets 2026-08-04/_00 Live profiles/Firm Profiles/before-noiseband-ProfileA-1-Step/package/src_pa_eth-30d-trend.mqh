// ETH 30-day trend, long / flat (Firm Profiles 2026-12-24, profile A lane ELF2 of "Best 1-Step Add ETH Trend 2026-12-23").
// Rule (ETH 30 Day Trend Raw 2026-12-23 LF): at the first tick of each UTC day, momentum = last completed UTC-day close / close 30 days earlier - 1;
// > 0 = be long, otherwise flat. Lane addition (frozen in that study before any sim): protective stop 2 x ATR14 of the 14 completed UTC days before the
// entry day (simple mean of true ranges) from the entry price; after a stop-out stay flat until the signal has been flat on a later day (the raw rule's next long).
// Risk InpRiskPercent of the balance to that stop (lots rounded DOWN, broker minimum if below). Daily UTC bars are built from H1 bars, so any broker clock works.
#property strict
#property description "ETH 30-day trend (long / flat), 2 x ATR14 protective stop. Firm Profiles build 2026-12-24."
#include "FTMO_Trade.mqh"
input int    InpLookbackDays=30;
input int    InpAtrDays=14;
input double InpStopAtr=2.0;
input double InpRiskPercent=0.5;
input int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks
input long   InpMagic=26122401;
CTrade g_t; long g_lastDay=-1; datetime g_lastTry=0;

int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }
// completed UTC days before 'today' (index 0 = yesterday): high, low, close
int UtcDays(long today, int need, double &H[], double &L[], double &C[], long &D[])
  {
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_H1,0,(need+3)*24+48,r); if(n<=0) return 0;
   ArrayResize(H,0); ArrayResize(L,0); ArrayResize(C,0); ArrayResize(D,0); int off=SrvOffSec();
   for(int i=n-1;i>=0;i--)
     {
      long d=(long)((r[i].time-off)/86400); if(d>=today) continue;
      int k=ArraySize(D);
      if(k==0 || D[k-1]!=d){ if(k>=need) break; ArrayResize(H,k+1); ArrayResize(L,k+1); ArrayResize(C,k+1); ArrayResize(D,k+1); H[k]=r[i].high; L[k]=r[i].low; C[k]=r[i].close; D[k]=d; }
      else { H[k-1]=MathMax(H[k-1],r[i].high); L[k-1]=MathMin(L[k-1],r[i].low); }
     }
   return ArraySize(D);
  }
bool Has(ulong &tk){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; return true; } } return false; }
// UTC day of this EA's last stop-loss exit (-1 = none in the last 400 days)
long LastStopDay()
  {
   if(!HistorySelect(TimeCurrent()-400*86400,TimeCurrent()+60)) return -2;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol) continue;
      long e=HistoryDealGetInteger(d,DEAL_ENTRY); if(e==DEAL_ENTRY_IN) return -1;    // a later entry: the previous stop no longer matters
      if(e==DEAL_ENTRY_OUT || e==DEAL_ENTRY_OUT_BY) return HistoryDealGetInteger(d,DEAL_REASON)==DEAL_REASON_SL ? (long)(((datetime)HistoryDealGetInteger(d,DEAL_TIME)-SrvOffSec())/86400) : -1;
     }
   return -1;
  }
int OnInit(){ if(InpLookbackDays<2||InpAtrDays<2||InpStopAtr<=0||InpRiskPercent<=0) return INIT_PARAMETERS_INCORRECT; g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_t.SetDeviationInPoints(100000); return INIT_SUCCEEDED; }
void OnTick()
  {
   long today=(long)((TimeCurrent()-SrvOffSec())/86400); if(today==g_lastDay) return;
   if(TimeCurrent()-g_lastTry<5) return; g_lastTry=TimeCurrent();
   double H[],L[],C[]; long D[]; int need=MathMax(InpLookbackDays,InpAtrDays)+2;
   if(UtcDays(today,need,H,L,C,D)<need) return;
   double ret=C[0]/C[InpLookbackDays]-1.0; bool want=ret>0;
   ulong tk=0; bool pos=Has(tk);
   if(pos && !want){ if(g_t.PositionClose(tk) && g_t.ResultRetcode()==TRADE_RETCODE_DONE) g_lastDay=today; else PrintFormat("ETH 30D: close failed %u, retrying",g_t.ResultRetcode()); return; }
   if(pos || !want){ g_lastDay=today; return; }
   // flat and signal long: wait after a stop-out until the signal was flat decided on or after the stop day
   long sd=LastStopDay(); if(sd==-2) return;
   if(sd>=0)
     {
      bool flatSince=false; double h2[],l2[],c2[]; long d2[]; int n2=UtcDays(today,(int)(today-sd)+InpLookbackDays+2,h2,l2,c2,d2);
      for(int k=0;k+InpLookbackDays<n2 && d2[k]>=sd;k++){ if(!(c2[k]/c2[k+InpLookbackDays]-1.0>0)){ flatSince=true; break; } }   // signal of day d2[k]+1 (decided on its close)
      if(!flatSince){ g_lastDay=today; return; }
     }
   double tr=0; for(int i=0;i<InpAtrDays;i++) tr+=MathMax(H[i],C[i+1])-MathMin(L[i],C[i+1]); double atr=tr/InpAtrDays;
   MqlTick q; if(!SymbolInfoTick(_Symbol,q)) return; double entry=q.ask, sl=NormalizeDouble(entry-InpStopAtr*atr,_Digits); if(sl<=0||atr<=0) return;
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE_LOSS), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(tv<=0) tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE); if(tv<=0||ts<=0||st<=0) return;
   double perLot=(entry-sl)/ts*tv, money=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0, v=MathFloor(money/perLot/st)*st; if(v<mn) v=mn; v=MathMin(v,mx);
   if(g_t.Buy(NormalizeDouble(v,8),_Symbol,0,sl,0,"ETH 30D Trend") && g_t.ResultRetcode()==TRADE_RETCODE_DONE) g_lastDay=today; else PrintFormat("ETH 30D: buy failed %u, retrying",g_t.ResultRetcode());
  }
