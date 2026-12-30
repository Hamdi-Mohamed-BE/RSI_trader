// NQ pre-market box (reel DfvH89vKJUW) research EA, 2026-12-23. Box = high / low of M1 bars from InpBoxStart to 09:30 NY; first M(InpSignalTF) close outside the
// box with close time <= InpLastSignal -> market entry; stop = other side of the box (or box middle), target InpTargetR x risk (0 = none), optional breakeven at +1R,
// flat at InpExit NY (13:00 on early-close days); NYSE holidays skipped; one trade a day. Filters: 15m SMA50/200 trend, daily trend (prior RTH close vs SMA20 of RTH
// closes), long only. Risk = InpRiskPercent of the balance per trade (1R; Firm Profiles build). Times in New York (US DST rule) from server time - InpServerUtcOffset.
#property strict
#include "FTMO_Trade.mqh"
input int    InpBoxStartMin=540;     // minutes after NY midnight (09:00)
input int    InpSignalTF=5;
input int    InpLastSignalMin=630;   // 10:30
input int    InpStopMode=0;          // 0 other side of the box, 1 box middle
input double InpTargetR=3.0;
input bool   InpBreakeven=false;
input int    InpExitMin=960;         // 16:00
input int    InpDirection=0;         // 0 both, 1 long only, 2 short only
input bool   InpTrend15=false;
input bool   InpDailyTrend=false;
input double InpRiskPercent=0.5;   // % of the balance to the stop (research EA: fixed USD)
input bool   InpAdaptivePortfolioControls=false;   // unused, kept for the installer preset checks
input int    InpServerUtcOffset=0;
input int    InpMagic=26122310;
CTrade g_t; int g_done_day=-1; double g_entry=0, g_risk=0; bool g_be=false;
datetime HOL[]={D'2019.01.01',D'2019.01.21',D'2019.02.18',D'2019.04.19',D'2019.05.27',D'2019.07.04',D'2019.09.02',D'2019.11.28',D'2019.12.25',D'2020.01.01',D'2020.01.20',D'2020.02.17',D'2020.04.10',D'2020.05.25',D'2020.07.03',D'2020.09.07',D'2020.11.26',D'2020.12.25',D'2021.01.01',D'2021.01.18',D'2021.02.15',D'2021.04.02',D'2021.05.31',D'2021.07.05',D'2021.09.06',D'2021.11.25',D'2021.12.24',D'2022.01.17',D'2022.02.21',D'2022.04.15',D'2022.05.30',D'2022.06.20',D'2022.07.04',D'2022.09.05',D'2022.11.24',D'2022.12.26',D'2023.01.02',D'2023.01.16',D'2023.02.20',D'2023.04.07',D'2023.05.29',D'2023.06.19',D'2023.07.04',D'2023.09.04',D'2023.11.23',D'2023.12.25',D'2024.01.01',D'2024.01.15',D'2024.02.19',D'2024.03.29',D'2024.05.27',D'2024.06.19',D'2024.07.04',D'2024.09.02',D'2024.11.28',D'2024.12.25',D'2025.01.01',D'2025.01.09',D'2025.01.20',D'2025.02.17',D'2025.04.18',D'2025.05.26',D'2025.06.19',D'2025.07.04',D'2025.09.01',D'2025.11.27',D'2025.12.25',D'2026.01.01',D'2026.01.19',D'2026.02.16',D'2026.04.03',D'2026.05.25',D'2026.06.19',D'2026.07.03',D'2026.09.07',D'2026.11.26',D'2026.12.25',D'2027.01.01',D'2027.01.18',D'2027.02.15',D'2027.03.26',D'2027.05.31',D'2027.06.18',D'2027.07.05',D'2027.09.06',D'2027.11.25',D'2027.12.24'};
int NthSunday(int y,int mo,int n){ MqlDateTime s; s.year=y; s.mon=mo; s.day=1; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); int first=1+(7-s.day_of_week)%7; return first+7*(n-1); }
int NyOffset(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); int y=s.year; MqlDateTime a; a.year=y; a.mon=3; a.day=NthSunday(y,3,2); a.hour=7; a.min=0; a.sec=0;
   MqlDateTime b; b.year=y; b.mon=11; b.day=NthSunday(y,11,1); b.hour=6; b.min=0; b.sec=0; return (utc>=StructToTime(a) && utc<StructToTime(b)) ? -4 : -5; }
int SrvOffSec(){ if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffset*3600; datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffset*3600; return (int)MathRound((double)(s-u)/1800.0)*1800; }   // live: broker clock
datetime ToNy(datetime srv){ datetime u=srv-SrvOffSec(); return u+NyOffset(u)*3600; }
datetime NyToSrv(datetime ny){ datetime u=ny+5*3600; if(NyOffset(u-3600)==-4) u=ny+4*3600; return u+SrvOffSec(); }
bool Holiday(datetime nyday){ for(int i=0;i<ArraySize(HOL);i++) if(HOL[i]==nyday) return true; return false; }
bool EarlyClose(datetime nyday){ MqlDateTime s; TimeToStruct(nyday,s); if(s.mon==12 && s.day==24) return true; if(s.mon==7 && s.day==3) return !Holiday(nyday);
   if(s.mon==11 && s.day_of_week==5){ for(int i=0;i<ArraySize(HOL);i++) if(HOL[i]==nyday-86400) return true; } return false; }
bool Has(ulong &tk){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; return true; } } return false; }
double RthClose(datetime nyday){ MqlRates r[]; datetime a=NyToSrv(nyday+570*60), b=NyToSrv(nyday+960*60)-60; int n=CopyRates(_Symbol,PERIOD_M1,a,b,r); return n>0 ? r[n-1].close : 0; }
int DailyTrend(datetime nyday){ double c[]; ArrayResize(c,0); datetime d=nyday-86400; int guard=0;
   while(ArraySize(c)<21 && guard<60){ MqlDateTime s; TimeToStruct(d,s); if(s.day_of_week>0 && s.day_of_week<6 && !Holiday(d)){ double x=RthClose(d); if(x>0){ int k=ArraySize(c); ArrayResize(c,k+1); c[k]=x; } } d-=86400; guard++; }
   if(ArraySize(c)<21) return 0; double sm=0; for(int i=1;i<21;i++) sm+=c[i-1]; sm/=20.0; return c[0]>sm ? 1 : (c[0]<sm ? -1 : 0); }
int g_h50=INVALID_HANDLE, g_h200=INVALID_HANDLE;
bool TakenToday(datetime nyday){ if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      datetime x=ToNy((datetime)HistoryDealGetInteger(d,DEAL_TIME)); if(x-x%86400==nyday) return true; }
   return false; }
int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); if(InpRiskPercent<=0) return INIT_PARAMETERS_INCORRECT;
   if(InpTrend15){ g_h50=iMA(_Symbol,PERIOD_M15,50,0,MODE_SMA,PRICE_CLOSE); g_h200=iMA(_Symbol,PERIOD_M15,200,0,MODE_SMA,PRICE_CLOSE); if(g_h50==INVALID_HANDLE||g_h200==INVALID_HANDLE) return INIT_FAILED; }
   return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime ny=ToNy(TimeCurrent()); datetime nyday=ny-ny%86400; int mn=(int)((ny-nyday)/60);
   MqlDateTime s; TimeToStruct(nyday,s);
   int ex=InpExitMin; if(EarlyClose(nyday) && ex>780) ex=780;
   ulong tk=0;
   if(Has(tk))
     {
      if(mn>=ex || (int)(ToNy((datetime)PositionGetInteger(POSITION_TIME))/86400)!=(int)(nyday/86400)){ g_t.PositionClose(tk); return; }   // restart-safe
      if(InpBreakeven && g_risk<=0 && !(bool)MQLInfoInteger(MQL_TESTER)){ double op=PositionGetDouble(POSITION_PRICE_OPEN), osl=PositionGetDouble(POSITION_SL); if(osl>0){ g_entry=op; g_risk=MathAbs(op-osl); g_be=(g_risk<_Point); } }   // restart-safe breakeven
      if(InpBreakeven && !g_be && g_risk>0)
        { bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY; MqlTick t; SymbolInfoTick(_Symbol,t);
          double fav=buy ? t.bid-g_entry : g_entry-t.ask;
          if(fav>=g_risk){ double sl=PositionGetDouble(POSITION_SL); double nsl=g_entry; if((buy && nsl>sl) || (!buy && nsl<sl)){ if(g_t.PositionModify(tk,nsl,PositionGetDouble(POSITION_TP))) g_be=true; } } }
      return;
     }
   if(s.day_of_week==0 || s.day_of_week==6 || Holiday(nyday) || g_done_day==(int)(nyday/86400)) return;
   if(TakenToday(nyday)){ g_done_day=(int)(nyday/86400); return; }   // restart-safe one entry per NY day
   if(mn<570+InpSignalTF || mn>InpLastSignalMin || mn>=ex) return;
   // new signal-bar close?
   static datetime last_check=0; datetime srv=TimeCurrent(); datetime bar=srv-srv%(InpSignalTF*60); if(bar==last_check) return; last_check=bar;
   int closeMin=mn-mn%InpSignalTF; if(closeMin<570+InpSignalTF || closeMin>InpLastSignalMin) return;
   MqlRates b[]; int nb=CopyRates(_Symbol,PERIOD_M1,NyToSrv(nyday+InpBoxStartMin*60),NyToSrv(nyday+570*60)-60,b);
   if(nb*3<(570-InpBoxStartMin)*2) { g_done_day=(int)(nyday/86400); return; }
   double hi=-1e18, lo=1e18; for(int i=0;i<nb;i++){ hi=MathMax(hi,b[i].high); lo=MathMin(lo,b[i].low); }
   // scan every signal bar from 09:30 to now (first close outside wins; earlier closes inside)
   for(int cm=570+InpSignalTF; cm<=closeMin; cm+=InpSignalTF)
     {
      MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,NyToSrv(nyday+(cm-InpSignalTF)*60),NyToSrv(nyday+cm*60)-60,r); if(n<=0) continue;
      double cl=r[n-1].close; int side=cl>hi ? 1 : (cl<lo ? -1 : 0); if(side==0) continue;
      g_done_day=(int)(nyday/86400); if(cm<closeMin) return;    // an earlier breakout already decided the day
      if(InpDirection==1 && side<0) return; if(InpDirection==2 && side>0) return;
      if(InpTrend15){ double a50[],a200[]; int h1=g_h50, h2=g_h200;
         if(CopyBuffer(h1,0,1,1,a50)<1 || CopyBuffer(h2,0,1,1,a200)<1) return; int up=a50[0]>a200[0] ? 1 : (a50[0]<a200[0] ? -1 : 0); if(up!=side) return; }
      if(InpDailyTrend && DailyTrend(nyday)!=side) return;
      MqlTick t; if(!SymbolInfoTick(_Symbol,t)) return; double entry=side>0 ? t.ask : t.bid; double sl=InpStopMode==1 ? (hi+lo)/2 : (side>0 ? lo : hi);
      double risk=side*(entry-sl); if(risk<=0) return; double tp=InpTargetR>0 ? entry+side*InpTargetR*risk : 0;
      double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mi=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
      double lots=MathMax(mi,MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/(risk/ts*tv)/st)*st);
      bool ok=side>0 ? g_t.Buy(lots,_Symbol,0,sl,tp,"nq box") : g_t.Sell(lots,_Symbol,0,sl,tp,"nq box");
      if(ok){ g_entry=entry; g_risk=risk; g_be=false; }
      return;
     }
  }
