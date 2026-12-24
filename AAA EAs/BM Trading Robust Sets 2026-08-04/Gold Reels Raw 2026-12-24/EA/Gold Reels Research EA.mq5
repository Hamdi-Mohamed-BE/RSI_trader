// Calyx 2026-12-24: gold rules from the tradebydata_en reels (transcripts via saveto.ai), raw research EA. Rules: RULES.md of Gold Reels Raw 2026-12-24.
// Server time = UTC (XAUUSD.exm1 = Exness M1 bars, 24 h sessions). Stop rules risk InpRiskUSD per trade (fixed, not compounding); no-stop rules trade InpLots.
// Mode 1 London first hour box (+ 13:30-14:30 retry), 2 M30 SMA10/50 stop-and-reverse, 6 first 30-min candle direction 10R, 7 4pm theory three M30 candles 1R,
// 8 08:20 NY +-0.1% straddle, 9 first M5 candle green + above prior 16:00 price (long), 11 first M15 candle breakout 0.3% / 1%, 13 H4 candle straddle (NY-aligned).
#property strict
#include <Trade/Trade.mqh>
input int    InpMode=1;
input double InpRiskUSD=1000;
input double InpLots=1.0;
input int    InpSideCtl=0;      // 0 rule side, 9 random side (direction rules 2 / 6 / 9 controls), 8 = mode 9 buys every day
input int    InpSeed=1;
input int    InpShiftMin=0;     // control: shift every rule time by N minutes
input double InpStopATR=0;     // mode 9: 0 = no stop (video rule); K = protective stop K x D1 ATR(14) (2026-12-24 profile fit)
input long   InpMagic=26122420;
CTrade g_t; int g_day=-1; bool f1,f2,f3,f4; double g_p16=0; int g_p16day=-1;
double g_h=-1,g_l=-1; int g_lastBoundary=-1;

int NthSunday(int y,int mo,int n){ MqlDateTime s; s.year=y; s.mon=mo; s.day=1; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); return 1+(7-s.day_of_week)%7+7*(n-1); }
datetime At(int y,int mo,int d,int h){ MqlDateTime s; s.year=y; s.mon=mo; s.day=d; s.hour=h; s.min=0; s.sec=0; return StructToTime(s); }
int LastSun(int y,int mo){ MqlDateTime s; s.year=y; s.mon=mo; s.day=31; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); return 31-s.day_of_week; }
int OffNY(datetime u){ MqlDateTime s; TimeToStruct(u,s); return (u>=At(s.year,3,NthSunday(s.year,3,2),7) && u<At(s.year,11,NthSunday(s.year,11,1),6)) ? -4*3600 : -5*3600; }
int OffLDN(datetime u){ MqlDateTime s; TimeToStruct(u,s); return (u>=At(s.year,3,LastSun(s.year,3),1) && u<At(s.year,10,LastSun(s.year,10),1)) ? 3600 : 0; }
int Off(datetime u){ return InpMode==1 ? OffLDN(u) : OffNY(u); }
datetime Loc(datetime u){ return u+Off(u); }
int DayKey(datetime l){ return (int)(l/86400); }
int MinOf(datetime l){ return (int)((l%86400)/60); }
datetime LocToUtc(datetime l){ return l-Off(l-Off(l)); }
bool At_(int m,int target){ int t=target+InpShiftMin; return m>=t && m<t+5; }

bool Box(int dk,int m0,int m1,double &o,double &h,double &l,double &c)
  {
   datetime a=LocToUtc((datetime)dk*86400+m0*60), b=LocToUtc((datetime)dk*86400+m1*60)-60; MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M1,a,b,r); if(n<=0) return false;
   o=r[0].open; c=r[n-1].close; h=r[0].high; l=r[0].low; for(int i=1;i<n;i++){ h=MathMax(h,r[i].high); l=MathMin(l,r[i].low); } return true;
  }
double Lots(double dist)
  {
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tv<=0 || ts<=0){ ts=SymbolInfoDouble(_Symbol,SYMBOL_POINT); tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE)*ts; }
   double st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(dist<=0) return 0; double v=MathFloor(InpRiskUSD/(dist/ts*tv)/st)*st; return MathMin(mx,MathMax(mn,v));
  }
int NPos(){ int n=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic) n++; } return n; }
int NOrd(){ int n=0; for(int i=OrdersTotal()-1;i>=0;i--){ ulong k=OrderGetTicket(i); if(k && OrderGetInteger(ORDER_MAGIC)==InpMagic) n++; } return n; }
void DelOrders(){ for(int i=OrdersTotal()-1;i>=0;i--){ ulong k=OrderGetTicket(i); if(k && OrderGetInteger(ORDER_MAGIC)==InpMagic) g_t.OrderDelete(k); } }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_t.PositionClose(k); } }
double N(double p){ return NormalizeDouble(p,_Digits); }
void Straddle(double hi,double lo,double tpR)   // OCO buy stop hi / sell stop lo, stop at the other level, target tpR x distance (0 = none)
  {
   double d=hi-lo; if(d<=0) return; double v=Lots(d), ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(hi>ask) g_t.BuyStop(v,N(hi),_Symbol,N(lo),tpR>0?N(hi+tpR*d):0);
   if(lo<bid) g_t.SellStop(v,N(lo),_Symbol,N(hi),tpR>0?N(lo-tpR*d):0);
  }
bool TradedToday(int dk){ HistorySelect(LocToUtc((datetime)dk*86400),TimeCurrent()+60); for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong k=HistoryDealGetTicket(i); if(HistoryDealGetInteger(k,DEAL_MAGIC)==InpMagic && HistoryDealGetInteger(k,DEAL_ENTRY)==DEAL_ENTRY_IN) return true; } return false; }
int Side(int rule){ if(InpSideCtl==9) return (MathRand()%2==0)?1:-1; return rule; }
int g_hf=INVALID_HANDLE,g_hs=INVALID_HANDLE,g_atr=INVALID_HANDLE; datetime g_bar=0;

int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_t.SetDeviationInPoints(1000); MathSrand(InpSeed);
   if(InpMode==2){ g_hf=iMA(_Symbol,PERIOD_M30,10,0,MODE_SMA,PRICE_CLOSE); g_hs=iMA(_Symbol,PERIOD_M30,50,0,MODE_SMA,PRICE_CLOSE); } if(InpStopATR>0) g_atr=iATR(_Symbol,PERIOD_D1,14); return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime u=TimeCurrent(), l=Loc(u); int dk=DayKey(l), m=MinOf(l); MqlDateTime s; TimeToStruct(l,s);
   if(dk!=g_day){ g_day=dk; f1=f2=f3=f4=false; }
   if(NPos()>0 && InpMode!=2 && InpMode!=11) DelOrders();   // OCO: a fill cancels the other order
   if(InpMode==2)
     {
      datetime b=iTime(_Symbol,PERIOD_M30,0); if(b==g_bar) return; g_bar=b; double f[],sl[]; ArraySetAsSeries(f,true); ArraySetAsSeries(sl,true);
      if(CopyBuffer(g_hf,0,1,2,f)<2 || CopyBuffer(g_hs,0,1,2,sl)<2) return;
      int sig = (f[0]>sl[0] && f[1]<=sl[1]) ? 1 : ((f[0]<sl[0] && f[1]>=sl[1]) ? -1 : 0); if(sig==0) return; sig=Side(sig);
      for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic){ if((PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)==(sig>0)) return; g_t.PositionClose(k); } }
      if(sig>0) g_t.Buy(InpLots,_Symbol); else g_t.Sell(InpLots,_Symbol); return;
     }
   if(InpMode==13)
     {
      double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      int hr=s.hour; int bkey=dk*24+hr;
      bool boundary = (hr%4==2) && bkey!=g_lastBoundary && m%60<5;
      if(boundary)
        {
         g_lastBoundary=bkey;
         if(g_h>0 && NPos()==0){ DelOrders(); Straddle(g_h+0.10,g_l-0.10,0); }
         g_h=-1; g_l=-1;
        }
      if(g_h<0){ g_h=bid; g_l=bid; } g_h=MathMax(g_h,bid); g_l=MathMin(g_l,bid);
      if(m>=16*60+55 && m<17*60+5){ CloseAll(); DelOrders(); }
     }
   if(InpMode==13) return;
   if(s.day_of_week<1 || s.day_of_week>5) return;
   double o,h,lo,c;
   if(InpMode==1)
     {
      if(!f1 && At_(m,9*60)){ f1=true; if(Box(dk,8*60+InpShiftMin,9*60+InpShiftMin,o,h,lo,c)) Straddle(h,lo,0); }
      if(!f2 && At_(m,14*60+30)){ f2=true; if(NPos()==0){ DelOrders(); if(Box(dk,13*60+30+InpShiftMin,14*60+30+InpShiftMin,o,h,lo,c)) Straddle(h,lo,0); } }
      if(m>=16*60+55+InpShiftMin){ CloseAll(); DelOrders(); }
     }
   else if(InpMode==7)
     {
      if(!f1 && At_(m,11*60)){ f1=true; if(Box(dk,9*60+30+InpShiftMin,11*60+InpShiftMin,o,h,lo,c)) Straddle(h,lo,1.0); }
      if(m>=16*60+InpShiftMin){ CloseAll(); DelOrders(); }
     }
   else if(InpMode==8)
     {
      if(!f1 && At_(m,8*60+20)){ f1=true; double p=SymbolInfoDouble(_Symbol,SYMBOL_BID); Straddle(p*1.001,p*0.999,0); }
      if(m>=13*60+30+InpShiftMin){ CloseAll(); DelOrders(); }
     }
   else if(InpMode==11)
     {
      if(!f1 && At_(m,9*60+45)){ f1=true; if(Box(dk,9*60+30+InpShiftMin,9*60+45+InpShiftMin,o,h,lo,c) && h>lo)
         { double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), db=MathMin(0.003*h,h-lo), ds=MathMin(0.003*lo,h-lo);
           if(h>ask) g_t.BuyStop(Lots(db),N(h),_Symbol,N(h-db),N(h*1.01)); if(lo<bid) g_t.SellStop(Lots(ds),N(lo),_Symbol,N(lo+ds),N(lo*0.99)); } }
      if(m>=15*60+45+InpShiftMin){ CloseAll(); DelOrders(); }
     }
   else if(InpMode==6)
     {
      if(!f1 && At_(m,10*60)){ f1=true; if(Box(dk,9*60+30+InpShiftMin,10*60+InpShiftMin,o,h,lo,c) && c!=o)
         { int sd=Side(c>o?1:-1); double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
           if(sd>0 && ask>lo){ double d=ask-lo; g_t.Buy(Lots(d),_Symbol,0,N(lo),N(ask+10*d)); }
           if(sd<0 && bid<h){ double d=h-bid; g_t.Sell(Lots(d),_Symbol,0,N(h),N(bid-10*d)); } } }
      if(m>=16*60+InpShiftMin) CloseAll();
     }
   else if(InpMode==9)
     {
      if(m>=16*60+InpShiftMin && g_p16day!=dk){ g_p16day=dk; g_p16=SymbolInfoDouble(_Symbol,SYMBOL_BID); }
      if(!f1 && At_(m,9*60+35)){ f1=true; if(g_p16>0 && g_p16day==dk-1+((s.day_of_week==1)?-2:0) && Box(dk,9*60+30+InpShiftMin,9*60+35+InpShiftMin,o,h,lo,c))
         { bool sig = o>g_p16 && c>o; if(InpSideCtl==9) sig = (MathRand()%2==0); if(InpSideCtl==8) sig=true; if(sig){ double sl=0; if(InpStopATR>0){ double a[]; if(CopyBuffer(g_atr,0,1,1,a)<1 || a[0]<=0) return; sl=N(SymbolInfoDouble(_Symbol,SYMBOL_ASK)-InpStopATR*a[0]); } g_t.Buy(InpLots,_Symbol,0,sl); } } }
      if(m>=16*60+InpShiftMin) CloseAll();
     }
  }
