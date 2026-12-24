// LW Breakout Optimization 2026-12-23: copy of the YouTube Pair research EA + LW options (defaults = raw, mode 1 identical).
// YouTube Pair 2026-12-23 research EA (raw rules from the two video descriptions; RULES.md).
// Mode 0 GOLD ORB (Alpha Unpacked 2FrfwnzsNBk): range = M1 bars 09:30-09:44 NY; at 09:45 buy stop at the high + sell stop at the low, each side once a day (both may fill);
//   SL = the CLOSER of 0.3% of price and the opposite range side; TP 1% of price; pendings deleted 15:30 NY; positions closed 15:45 NY.
// Mode 1 LARRY WILLIAMS (Algovibes Fo2Py_v-vt4): open = open of the 09:30 NY M1 bar; prior range = prior RTH 09:30-16:00 high - low;
//   buy stop at open + InpK x range, sell stop at open - InpK x range; first fill cancels the other (InpReverse: the other stays and reverses); no stop; out at 15:59 NY.
// NYSE holidays skipped; early-close days: everything flat 12:59 NY (pendings removed). Times NY from server time - InpServerUtcOffset (US DST).
// Size: InpRiskUSD to the stop (mode 0) or InpNotional x 1 (mode 1, 1R = 1% of notional); InpFixedLots > 0 overrides (claim check).
#property strict
#include <Trade/Trade.mqh>
input int    InpMode=0;
input double InpRiskUSD=100.0;
input double InpNotional=10000.0;
input double InpFixedLots=0.0;
input double InpK=0.5;
input bool   InpReverse=false;
input double InpStopPct=0.3;
input double InpTargetPct=1.0;
input int    InpServerUtcOffset=0;
input int    InpMagic=26122320;
input int    InpLwAnchor=0;        // 0 09:30 open, 1 prior RTH close
input int    InpLwStartMin=570;    // first trigger minute (NY); at the start a level already passed = market entry
input int    InpLwLastMin=959;     // pendings removed at this minute
input int    InpLwExitMin=959;     // flat
input double InpLwStopMul=0.0;     // stop = entry -/+ mul x range (0 = none)
input int    InpLwMgmt=0;          // 0 none, 1 breakeven after +0.5 range, 2 trail 0.5 range after +0.5 range, 3 trail 1.0 range
input bool   InpLwNarrow=false;
input double InpLwTargetMul=0.0;   // target = entry +/- mul x range (0 = none)    // trade only if the prior RTH range < median of the last 20 RTH ranges
double g_rg=0, g_fav=0;
CTrade g_t; int g_day=-1; bool g_placed=false, g_buy_used=false, g_sell_used=false;
datetime HOL[]={D'2019.01.01',D'2019.01.21',D'2019.02.18',D'2019.04.19',D'2019.05.27',D'2019.07.04',D'2019.09.02',D'2019.11.28',D'2019.12.25',D'2020.01.01',D'2020.01.20',D'2020.02.17',D'2020.04.10',D'2020.05.25',D'2020.07.03',D'2020.09.07',D'2020.11.26',D'2020.12.25',D'2021.01.01',D'2021.01.18',D'2021.02.15',D'2021.04.02',D'2021.05.31',D'2021.07.05',D'2021.09.06',D'2021.11.25',D'2021.12.24',D'2022.01.17',D'2022.02.21',D'2022.04.15',D'2022.05.30',D'2022.06.20',D'2022.07.04',D'2022.09.05',D'2022.11.24',D'2022.12.26',D'2023.01.02',D'2023.01.16',D'2023.02.20',D'2023.04.07',D'2023.05.29',D'2023.06.19',D'2023.07.04',D'2023.09.04',D'2023.11.23',D'2023.12.25',D'2024.01.01',D'2024.01.15',D'2024.02.19',D'2024.03.29',D'2024.05.27',D'2024.06.19',D'2024.07.04',D'2024.09.02',D'2024.11.28',D'2024.12.25',D'2025.01.01',D'2025.01.09',D'2025.01.20',D'2025.02.17',D'2025.04.18',D'2025.05.26',D'2025.06.19',D'2025.07.04',D'2025.09.01',D'2025.11.27',D'2025.12.25',D'2026.01.01',D'2026.01.19',D'2026.02.16',D'2026.04.03',D'2026.05.25',D'2026.06.19',D'2026.07.03',D'2026.09.07',D'2026.11.26',D'2026.12.25',D'2027.01.01',D'2027.01.18',D'2027.02.15',D'2027.03.26',D'2027.05.31',D'2027.06.18',D'2027.07.05',D'2027.09.06',D'2027.11.25',D'2027.12.24'};
int NthSunday(int y,int mo,int n){ MqlDateTime s; s.year=y; s.mon=mo; s.day=1; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); int first=1+(7-s.day_of_week)%7; return first+7*(n-1); }
int NyOffset(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); int y=s.year; MqlDateTime a; a.year=y; a.mon=3; a.day=NthSunday(y,3,2); a.hour=7; a.min=0; a.sec=0;
   MqlDateTime b; b.year=y; b.mon=11; b.day=NthSunday(y,11,1); b.hour=6; b.min=0; b.sec=0; return (utc>=StructToTime(a) && utc<StructToTime(b)) ? -4 : -5; }
datetime ToNy(datetime srv){ datetime u=srv-InpServerUtcOffset*3600; return u+NyOffset(u)*3600; }
datetime NyToSrv(datetime ny){ datetime u=ny+5*3600; if(NyOffset(u-3600)==-4) u=ny+4*3600; return u+InpServerUtcOffset*3600; }
bool Holiday(datetime nyday){ for(int i=0;i<ArraySize(HOL);i++) if(HOL[i]==nyday) return true; return false; }
bool EarlyClose(datetime nyday){ MqlDateTime s; TimeToStruct(nyday,s); if(s.mon==12 && s.day==24) return true; if(s.mon==7 && s.day==3) return !Holiday(nyday);
   if(s.mon==11 && s.day_of_week==5){ for(int i=0;i<ArraySize(HOL);i++) if(HOL[i]==nyday-86400) return true; } return false; }
bool Has(ulong &tk){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; return true; } } return false; }
double RthClose(datetime nyday){ MqlRates r[]; datetime a=NyToSrv(nyday+570*60), b=NyToSrv(nyday+960*60)-60; int n=CopyRates(_Symbol,PERIOD_M1,a,b,r); return n>0 ? r[n-1].close : 0; }
int DailyTrend(datetime nyday){ double c[]; ArrayResize(c,0); datetime d=nyday-86400; int guard=0;
   while(ArraySize(c)<21 && guard<60){ MqlDateTime s; TimeToStruct(d,s); if(s.day_of_week>0 && s.day_of_week<6 && !Holiday(d)){ double x=RthClose(d); if(x>0){ int k=ArraySize(c); ArrayResize(c,k+1); c[k]=x; } } d-=86400; guard++; }
   if(ArraySize(c)<21) return 0; double sm=0; for(int i=1;i<21;i++) sm+=c[i-1]; sm/=20.0; return c[0]>sm ? 1 : (c[0]<sm ? -1 : 0); }

int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); return INIT_SUCCEEDED; }
double Norm(double p){ double ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE); return NormalizeDouble(MathRound(p/ts)*ts,_Digits); }
double LotsFor(double riskPts){ double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mi=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(InpFixedLots>0) return InpFixedLots; double l=InpRiskUSD/(riskPts/ts*tv); return MathMax(mi,MathFloor(l/st)*st); }
double LotsNotional(double px){ double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mi=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(InpFixedLots>0) return InpFixedLots; double perLot=px/ts*tv; return MathMax(mi,MathFloor(InpNotional/perLot/st)*st); }
void Flatten(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) g_t.PositionClose(k); } }
void DeletePend(){ for(int i=OrdersTotal()-1;i>=0;i--){ ulong k=OrderGetTicket(i); if(k && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) g_t.OrderDelete(k); } }
int CountPos(int &dir){ int n=0; dir=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ n++; dir=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1; } } return n; }
int CountPend(){ int n=0; for(int i=OrdersTotal()-1;i>=0;i--){ ulong k=OrderGetTicket(i); if(k && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) n++; } return n; }
bool RthRange(datetime nyday,double &hi,double &lo){ MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,NyToSrv(nyday+570*60),NyToSrv(nyday+960*60)-60,r); if(n<300) return false;
   hi=-1e18; lo=1e18; for(int i=0;i<n;i++){ hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); } return true; }
void OnTradeTransaction(const MqlTradeTransaction &tr,const MqlTradeRequest &rq,const MqlTradeResult &rs)
  {
   if(tr.type!=TRADE_TRANSACTION_DEAL_ADD || InpMode!=1) return;
   if(!HistoryDealSelect(tr.deal) || HistoryDealGetInteger(tr.deal,DEAL_MAGIC)!=InpMagic || HistoryDealGetInteger(tr.deal,DEAL_ENTRY)!=DEAL_ENTRY_IN) return;
   int dir=(int)(HistoryDealGetInteger(tr.deal,DEAL_TYPE)==DEAL_TYPE_BUY?1:-1);
   if(!InpReverse){ DeletePend(); return; }
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol && (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1)!=dir) g_t.PositionClose(k); }
  }
void OnTick()
  {
   datetime ny=ToNy(TimeCurrent()); datetime nyday=ny-ny%86400; int mn=(int)((ny-nyday)/60); MqlDateTime s; TimeToStruct(nyday,s);
   bool early=EarlyClose(nyday); int lastEntry= InpMode==0 ? (early?779:930) : (early?MathMin(779,InpLwLastMin):InpLwLastMin); int flat= InpMode==0 ? (early?779:945) : (early?MathMin(779,InpLwExitMin):InpLwExitMin);
   int d=(int)(nyday/86400); if(d!=g_day){ g_day=d; g_placed=false; g_buy_used=false; g_sell_used=false; }
   if(mn>=lastEntry) DeletePend();
   if(mn>=flat){ Flatten(); return; }
   if(InpMode==1 && InpLwMgmt>0 && g_rg>0)
     { for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(!k || PositionGetInteger(POSITION_MAGIC)!=InpMagic || PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
         bool b=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY; double e=PositionGetDouble(POSITION_PRICE_OPEN), cur=PositionGetDouble(POSITION_SL); MqlTick q; SymbolInfoTick(_Symbol,q);
         double f=b ? q.bid-e : e-q.ask; if(f>g_fav) g_fav=f; if(g_fav<0.5*g_rg) continue;
         double ns = InpLwMgmt==1 ? e : (b ? e+g_fav-(InpLwMgmt==2?0.5:1.0)*g_rg : e-g_fav+(InpLwMgmt==2?0.5:1.0)*g_rg); ns=Norm(ns);
         if((b && (cur==0 || ns>cur) && ns<q.bid) || (!b && (cur==0 || ns<cur) && ns>q.ask)) g_t.PositionModify(k,ns,PositionGetDouble(POSITION_TP)); } }
   if(s.day_of_week==0 || s.day_of_week==6 || Holiday(nyday) || g_placed) return;
   MqlTick t; if(!SymbolInfoTick(_Symbol,t)) return;
   if(InpMode==0)
     {
      if(mn<585) return;
      MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,NyToSrv(nyday+570*60),NyToSrv(nyday+585*60)-60,r); g_placed=true; if(n<10) return;
      double hi=-1e18, lo=1e18; for(int i=0;i<n;i++){ hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); }
      double bsl=MathMax(lo,hi*(1-InpStopPct/100)), ssl=MathMin(hi,lo*(1+InpStopPct/100));
      if(t.ask<hi){ double rp=hi-bsl; if(rp>0) g_t.BuyStop(LotsFor(rp),Norm(hi),_Symbol,Norm(bsl),Norm(hi*(1+InpTargetPct/100)),ORDER_TIME_GTC,0,"gold orb"); }
      if(t.bid>lo){ double rp=ssl-lo; if(rp>0) g_t.SellStop(LotsFor(rp),Norm(lo),_Symbol,Norm(ssl),Norm(lo*(1-InpTargetPct/100)),ORDER_TIME_GTC,0,"gold orb"); }
     }
   else
     {
      if(mn<InpLwStartMin || mn>=lastEntry) return;
      g_placed=true; datetime p=nyday-86400; int guard=0; double hi=0, lo=0;
      while(guard<10){ MqlDateTime q; TimeToStruct(p,q); if(q.day_of_week>0 && q.day_of_week<6 && !Holiday(p) && RthRange(p,hi,lo)) break; p-=86400; guard++; }
      if(guard>=10 || hi<=lo) return;
      double rg=hi-lo; g_rg=rg;
      if(InpLwNarrow)
        { double r20[]; ArrayResize(r20,0); datetime p2=p; int g2=0;
          while(ArraySize(r20)<20 && g2<60){ MqlDateTime q; TimeToStruct(p2,q); double h2,l2; if(q.day_of_week>0 && q.day_of_week<6 && !Holiday(p2) && RthRange(p2,h2,l2)){ int z=ArraySize(r20); ArrayResize(r20,z+1); r20[z]=h2-l2; } p2-=86400; g2++; }
          if(ArraySize(r20)<20) return; ArraySort(r20); double med=(r20[9]+r20[10])/2.0; if(!(rg<med)) return; }
      double anc;
      if(InpLwAnchor==1){ MqlRates c[]; if(CopyRates(_Symbol,PERIOD_M1,NyToSrv(p+570*60),NyToSrv(p+960*60)-60,c)<1) return; anc=c[ArraySize(c)-1].close; }
      else { MqlRates r[]; if(CopyRates(_Symbol,PERIOD_M1,NyToSrv(nyday+570*60),NyToSrv(nyday+570*60),r)<1) return; anc=r[0].open; }
      double bl=Norm(anc+InpK*rg), sl=Norm(anc-InpK*rg); double lots=LotsNotional(anc);
      if(t.ask>=bl){ g_t.Buy(lots,_Symbol,0,InpLwStopMul>0?Norm(t.ask-InpLwStopMul*rg):0,InpLwTargetMul>0?Norm(t.ask+InpLwTargetMul*rg):0,"lw breakout"); g_fav=0; return; }
      if(t.bid<=sl){ g_t.Sell(lots,_Symbol,0,InpLwStopMul>0?Norm(t.bid+InpLwStopMul*rg):0,InpLwTargetMul>0?Norm(t.bid-InpLwTargetMul*rg):0,"lw breakout"); g_fav=0; return; }
      g_t.BuyStop(lots,bl,_Symbol,InpLwStopMul>0?Norm(bl-InpLwStopMul*rg):0,InpLwTargetMul>0?Norm(bl+InpLwTargetMul*rg):0,ORDER_TIME_GTC,0,"lw breakout");
      g_t.SellStop(lots,sl,_Symbol,InpLwStopMul>0?Norm(sl+InpLwStopMul*rg):0,InpLwTargetMul>0?Norm(sl-InpLwTargetMul*rg):0,ORDER_TIME_GTC,0,"lw breakout");
      g_fav=0;
     }
  }
