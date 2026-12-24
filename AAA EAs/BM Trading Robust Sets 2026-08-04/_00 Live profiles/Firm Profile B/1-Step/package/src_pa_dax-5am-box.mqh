// Calyx 2026-12-23: DAX 5 a.m. box breakout (Strange Labs video), raw research EA. RULES.md of DAX 5am Box Raw 2026-12-23. Server time = UTC; all rule times in Frankfurt time.
#property strict
#include "FTMO_Trade.mqh"
input double InpRiskPercent=0.5;      // % of the balance at risk to the stop (research EA: fixed USD)
input int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks
input double InpAtrMult=7.0;
input int    InpAtrPeriod=14;
input int    InpEmaPeriod=20;
input bool   InpTrendFilter=true;
input bool   InpSkipTuesday=true;
input int    InpBoxStartMin=540;      // 09:00 Frankfurt
input int    InpBoxEndMin=600;        // 10:00
input int    InpSignalCloseMin=660;   // 11:00 (the M15 bar opening 10:45)
input int    InpExitMin=1020;         // 17:00
input int    InpSide=0;               // 0 both, 1 long only, 2 short only
input long   InpMagic=26122301;
CTrade g_t; int g_atr=INVALID_HANDLE, g_ema=INVALID_HANDLE; int g_done=-1;

int DayKey(datetime loc); int MinOf(datetime loc);
datetime LastSunday(int y,int m){ MqlDateTime s; s.year=y; s.mon=m; s.day=31; s.hour=1; s.min=0; s.sec=0; if(m==3||m==10) s.day=31; datetime t=StructToTime(s); MqlDateTime x; TimeToStruct(t,x); return t-x.day_of_week*86400; }
int Offset(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); datetime a=LastSunday(s.year,3), b=LastSunday(s.year,10); return (utc>=a && utc<b)?7200:3600; }
int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }
datetime Loc(datetime srv){ datetime utc=srv-SrvOffSec(); return utc+Offset(utc); }   // live: server time -> UTC -> Frankfurt
bool DaxTakenToday(int dk){ if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      if(DayKey(Loc((datetime)HistoryDealGetInteger(d,DEAL_TIME)))==dk) return true; }
   return false; }
int DayKey(datetime loc){ MqlDateTime s; TimeToStruct(loc,s); return s.year*1000+s.day_of_year; }
int MinOf(datetime loc){ MqlDateTime s; TimeToStruct(loc,s); return s.hour*60+s.min; }

int OnInit(){ if(InpRiskPercent<=0) return INIT_PARAMETERS_INCORRECT; g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_atr=iATR(_Symbol,PERIOD_M15,InpAtrPeriod); g_ema=iMA(_Symbol,PERIOD_D1,InpEmaPeriod,0,MODE_EMA,PRICE_CLOSE);
   return (g_atr==INVALID_HANDLE||g_ema==INVALID_HANDLE)?INIT_FAILED:INIT_SUCCEEDED; }

bool HasPos(ulong &tk,datetime &opened){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=t; opened=(datetime)PositionGetInteger(POSITION_TIME); return true; } } return false; }

void OnTick()
  {
   datetime now=TimeCurrent(), loc=Loc(now); int m=MinOf(loc), dk=DayKey(loc); ulong tk; datetime op;
   if(HasPos(tk,op)){ if(m>=InpExitMin || DayKey(Loc(op))!=dk) g_t.PositionClose(tk); return; }
   if(dk==g_done || m<InpSignalCloseMin || m>=InpExitMin) return;
   g_done=dk;                                             // one decision per day (first tick at / after 11:00 Frankfurt)
   if(!(bool)MQLInfoInteger(MQL_TESTER) && DaxTakenToday(dk)) return;   // restart-safe
   if(m>=InpSignalCloseMin+15) return;                    // no tick in the 11:00 bar (gap) -> no trade
   MqlDateTime L; TimeToStruct(loc,L); if(InpSkipTuesday && L.day_of_week==2) return;
   MqlRates r[]; ArraySetAsSeries(r,true); if(CopyRates(_Symbol,PERIOD_M15,0,24,r)<24) return;
   double hi=-DBL_MAX, lo=DBL_MAX; int nb=0; double sig=0; bool have=false;
   for(int i=1;i<24;i++){ datetime bl=Loc(r[i].time); if(DayKey(bl)!=dk) continue; int bm=MinOf(bl);
      if(bm>=InpBoxStartMin && bm<InpBoxEndMin){ hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); nb++; }
      if(bm==InpSignalCloseMin-15){ sig=r[i].close; have=true; } }
   if(nb<4 || !have) { PrintFormat("DAXBOX skip day: box bars %d signal %d",nb,have); return; }
   int dir= sig>hi?1:(sig<lo?-1:0); if(dir==0) return;
   if((InpSide==1&&dir<0)||(InpSide==2&&dir>0)) return;
   if(InpTrendFilter){ double e[]; if(CopyBuffer(g_ema,0,1,1,e)!=1) return; double c1=iClose(_Symbol,PERIOD_D1,1); if(c1<=0) return; if(dir>0 && !(c1>e[0])) return; if(dir<0 && !(c1<e[0])) return; }
   double a[]; if(CopyBuffer(g_atr,0,1,1,a)!=1 || a[0]<=0) return; double dist=InpAtrMult*a[0];
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double lots=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/(dist/ts*tv); lots=MathMax(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),MathMin(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),MathFloor(lots/st)*st));   // rounded DOWN, minimum lot if below
   MqlTick t; SymbolInfoTick(_Symbol,t); int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   bool ok= dir>0 ? g_t.Buy(lots,_Symbol,0,NormalizeDouble(t.ask-dist,dg),0,"dax box") : g_t.Sell(lots,_Symbol,0,NormalizeDouble(t.bid+dist,dg),0,"dax box");
   PrintFormat("DAXBOX %s box %.1f-%.1f sig %.1f atr %.2f dist %.1f lots %.2f ok %d",dir>0?"BUY":"SELL",lo,hi,sig,a[0],dist,lots,ok);
  }
