// USDJPY Gotobi PLB Raw 2026-12-08 (RULES.md, frozen 2026-12-08). RESEARCH EA - never attach to a live chart.
// Strategy 1 = Gotobi fix short (sell 00:55 UTC, SL 12 pips, close 01:30 UTC on gotobi days; ALLDAYS = every weekday, for controls).
// Strategy 2 = PLB v4 overnight range breakout (ASSUMED rules: range 22:00-07:00 London, OCO stops at the edges, SL = opposite edge, flat 22:00 London).
// Server clock must be UTC (Exness / USDJPY.duka custom symbol): InpServerUTCOffsetHours = 0.
#property copyright "Calyx research"
#property version   "1.20"
#include "CNO_Trade.mqh"
#include "GotobiDates.mqh"

input int    InpStrategy=1;              // 1 Gotobi, 2 PLB
input double InpRiskPercent=0.5;         // % of balance risked to the stop (Gotobi 0.5, PLB 1.0)
input long   InpMagic=26120801;
input int    InpServerUTCOffsetHours=0;  // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks
// ---- Gotobi
input bool   InpAllDays=false;           // true = trade every weekday (control ledger)
input int    InpEntryMinuteUTC=55;       // minutes after 00:00 UTC (00:55 = 9:55 Tokyo)
input int    InpExitMinuteUTC=90;        // 01:30 UTC = 10:30 Tokyo
input double InpStopPips=12.0;
// ---- PLB
input int    InpRangeMode=0;             // 0 = 22:00 (prev day) -> 07:00 London; 1 = 00:00 -> 07:00 UTC (TOKYO)
input int    InpOrderHourLondon=7;       // pending orders placed at this London hour (range end)
input int    InpFlatHour=22;             // flat hour
input int    InpFlatClock=0;             // 0 London, 1 New York
input bool   InpOCO=true;
input double InpTargetR=0.0;             // 0 = no target
input bool   InpNarrow=false;            // range <= median of the previous 20 ranges
input double InpMaxRangeATR=3.0;         // skip if range > x ATR(14,D1)
input bool   InpRandomSide=false;        // control: only one random side
input int    InpSeed=1;

CTrade trade;
int  g_lastDay=0;          // Gotobi: last UTC date traded (YYYYMMDD)
int  g_lastSetup=0;        // PLB: last London date set up
double g_ranges[]; int g_atr=INVALID_HANDLE;

// ---------------- clock ----------------
int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUTCOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUTCOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}
datetime ToUTC(const datetime server){ return server-SrvOffSec(); }   // Best 1-Step build: live = broker clock
datetime FromUTC(const datetime utc){ return utc+SrvOffSec(); }
int NthSunday(const int y,const int m,const int n)   // n>0: n-th Sunday; n=-1: last Sunday
  {
   MqlDateTime s; ZeroMemory(s); s.year=y; s.mon=m; s.day=1; datetime t=StructToTime(s); TimeToStruct(t,s);
   int first=1+(7-s.day_of_week)%7;
   if(n>0) return first+7*(n-1);
   int dim=(m==2?((y%4==0&&(y%100!=0||y%400==0))?29:28):((m==4||m==6||m==9||m==11)?30:31));
   int last=first; while(last+7<=dim) last+=7; return last;
  }
datetime MkUTC(const int y,const int m,const int d,const int h){ MqlDateTime s; ZeroMemory(s); s.year=y; s.mon=m; s.day=d; s.hour=h; return StructToTime(s); }
int LondonOffset(const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc,p);
   datetime a=MkUTC(p.year,3,NthSunday(p.year,3,-1),1), b=MkUTC(p.year,10,NthSunday(p.year,10,-1),1);
   return (utc>=a && utc<b) ? 3600 : 0;
  }
int NewYorkOffset(const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc,p);
   datetime a=MkUTC(p.year,3,NthSunday(p.year,3,2),7), b=MkUTC(p.year,11,NthSunday(p.year,11,1),6);
   return (utc>=a && utc<b) ? -4*3600 : -5*3600;
  }
// UTC instant of local wall-clock time (y,m,d,h:00) in London (clock 0) or New York (clock 1)
datetime LocalToUTC(const int y,const int m,const int d,const int h,const int clock)
  {
   datetime guess=MkUTC(y,m,d,h);
   int off=(clock==0 ? LondonOffset(guess) : NewYorkOffset(guess));
   datetime utc=guess-off; off=(clock==0 ? LondonOffset(utc) : NewYorkOffset(utc)); return guess-off;
  }
int Key(const MqlDateTime &s){ return s.year*10000+s.mon*100+s.day; }

// ---------------- helpers ----------------
bool IsGotobi(const int key){ int n=ArraySize(g_gotobi); int lo=0,hi=n-1; while(lo<=hi){int mid=(lo+hi)/2; if(g_gotobi[mid]==key) return true; if(g_gotobi[mid]<key) lo=mid+1; else hi=mid-1;} return false; }
double Lots(const ENUM_ORDER_TYPE type,const double entry,const double sl)
  {
   double loss=0.0; if(!OrderCalcProfit(type,_Symbol,1.0,entry,sl,loss) || loss>=0.0) return 0.0;
   double money=UR_RiskBudget();   // Best 1-Step no guard: installer budget
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(money<=0.0) return 0.0;
   double v=MathFloor(money/(-loss)/step)*step; if(v<mn-1e-12){ PrintFormat("USDJPY Gotobi: budget %.2f fits %.4f lots < broker minimum %.2f; trading the minimum lot (risk %.2f)",money,money/(-loss),mn,-loss*mn); return mn; }   // Best 1-Step no guard 2026-12-08
   return MathMin(v,mx);
  }
int MyPositions(){ int n=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) n++; } return n; }
int MyOrders(){ int n=0; for(int i=OrdersTotal()-1;i>=0;i--){ ulong t=OrderGetTicket(i); if(t>0 && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) n++; } return n; }
void CloseAll(const string why)
  {
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) trade.PositionClose(t); }
   for(int i=OrdersTotal()-1;i>=0;i--){ ulong t=OrderGetTicket(i); if(t>0 && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) trade.OrderDelete(t); }
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(50);
   { MqlDateTime n; TimeToStruct(TimeCurrent(),n); if(Key(n)>g_gotobi[ArraySize(g_gotobi)-1]) Print("USDJPY Gotobi: the date table ends ",g_gotobi[ArraySize(g_gotobi)-1],", no more trades; regenerate GotobiDates.mqh (gotobi.py)"); }   // Best 1-Step build
   if(InpStrategy==2){ g_atr=iATR(_Symbol,PERIOD_D1,14); if(g_atr==INVALID_HANDLE) return INIT_FAILED; }
   MathSrand(InpSeed); ArrayResize(g_ranges,0);
   PrintFormat("USDJPY_GP init strategy=%d alldays=%d risk=%.2f gotobi_days=%d",InpStrategy,(int)InpAllDays,InpRiskPercent,ArraySize(g_gotobi));
   return INIT_SUCCEEDED;
  }

// ---------------- Gotobi ----------------
bool GtTakenToday(const int key){   // Best 1-Step build: after an EA / terminal restart g_lastDay is lost; one Gotobi trade per UTC day
   if(!HistorySelect(TimeCurrent()-2*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--){ ulong d=HistoryDealGetTicket(i); if(!d) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      MqlDateTime x; TimeToStruct(ToUTC((datetime)HistoryDealGetInteger(d,DEAL_TIME)),x); if(Key(x)==key) return true; }
   return false;}
void Gotobi()
  {
   datetime utc=ToUTC(TimeCurrent()); MqlDateTime s; TimeToStruct(utc,s); int mins=s.hour*60+s.min; int key=Key(s);
   if(MyPositions()>0)
     {
      for(int i=PositionsTotal()-1;i>=0;i--)
        {
         ulong t=PositionGetTicket(i); if(t==0 || PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
         MqlDateTime o; TimeToStruct(ToUTC((datetime)PositionGetInteger(POSITION_TIME)),o);
         if(Key(o)!=key || mins>=InpExitMinuteUTC) trade.PositionClose(t);
        }
      return;
     }
   if(key==g_lastDay || s.day_of_week<1 || s.day_of_week>5) return;
   if(mins<InpEntryMinuteUTC || mins>=InpExitMinuteUTC) return;
   bool gd=IsGotobi(key); if(!InpAllDays && !gd) return;
   if(GtTakenToday(key)){ g_lastDay=key; return; }   // Best 1-Step build: restart-safe one trade a day
   g_lastDay=key;
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), sl=NormalizeDouble(bid+InpStopPips*0.01,_Digits);
   double v=Lots(ORDER_TYPE_SELL,bid,sl); if(v<=0){ PrintFormat("USDJPY_GP size skip %d",key); return; }
   trade.Sell(v,_Symbol,0.0,sl,0.0,StringFormat("G%d %s",key,gd?"GOTOBI":"OTHER"));
  }

// ---------------- PLB ----------------
void PLB()
  {
   datetime utc=ToUTC(TimeCurrent());
   // flat time (London or New York local)
   int foff=(InpFlatClock==0 ? LondonOffset(utc) : NewYorkOffset(utc)); MqlDateTime fl; TimeToStruct(utc+foff,fl);
   if(fl.hour>=InpFlatHour && (MyPositions()>0 || MyOrders()>0)){ CloseAll("flat"); return; }
   MqlDateTime L; TimeToStruct(utc+LondonOffset(utc),L); int lkey=Key(L);
   // v1.20 Addendum 2: Friday / Dec 24 / Dec 31 backstop at 16:30 New York (the FX week ends 17:00 NY in every DST season; tester quotes can stop ~21:52 UTC)
   MqlDateTime N; TimeToStruct(utc+NewYorkOffset(utc),N);
   bool eve=(N.day_of_week==5 || (N.mon==12 && (N.day==24 || N.day==31)));
   if(eve && N.hour*60+N.min>=16*60+30 && (MyPositions()>0 || MyOrders()>0)){ CloseAll("eve"); return; }
   if(eve && N.hour*60+N.min>=16*60+30) return;   // no new setup after the backstop
   if((L.mon==12 && L.day==25) || (L.mon==1 && L.day==1)) return;   // no setup on Dec 25 / Jan 1
   // OCO
   if(InpOCO && MyPositions()>0 && MyOrders()>0) CloseAllOrdersOnly();
   if(lkey==g_lastSetup || L.day_of_week<1 || L.day_of_week>5 || L.hour<InpOrderHourLondon || L.hour>=InpFlatHour) return;
   if(InpFlatClock==0 && fl.hour>=InpFlatHour) return;
   g_lastSetup=lkey;
   datetime a,b;
   if(InpRangeMode==0){ datetime endu=LocalToUTC(L.year,L.mon,L.day,InpOrderHourLondon,0); MqlDateTime pd; TimeToStruct(endu-86400,pd);
                        a=LocalToUTC(pd.year,pd.mon,pd.day,22,0); b=endu; }
   else { a=MkUTC(L.year,L.mon,L.day,0); b=MkUTC(L.year,L.mon,L.day,7); }
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,FromUTC(a),FromUTC(b)-1,r);
   if(n<30){ PrintFormat("USDJPY_GP %d range bars %d skip",lkey,n); return; }
   double hi=r[0].high, lo=r[0].low; for(int i=1;i<n;i++){ hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); }
   double rg=hi-lo;
   double atr[1]; if(CopyBuffer(g_atr,0,1,1,atr)!=1 || rg<=0 || rg>InpMaxRangeATR*atr[0]){ PrintFormat("USDJPY_GP %d range %.3f atr skip",lkey,rg); Push(rg); return; }
   if(InpNarrow)
     {
      int k=ArraySize(g_ranges); bool ok=false;
      if(k>=20){ double c[]; ArrayResize(c,20); for(int i=0;i<20;i++) c[i]=g_ranges[k-20+i]; ArraySort(c); double med=(c[9]+c[10])/2.0; ok=(rg<=med); }
      Push(rg); if(!ok) return;
     }
   else Push(rg);
   int side=0; if(InpRandomSide) side=(MathRand()%2==0 ? 1 : -1);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   datetime exp=0;
   hi=NormalizeDouble(hi,_Digits); lo=NormalizeDouble(lo,_Digits);
   if(side>=0 && ask<hi)
     {
      double v=Lots(ORDER_TYPE_BUY,hi,lo), tp=(InpTargetR>0 ? NormalizeDouble(hi+InpTargetR*rg,_Digits) : 0.0);
      if(v>0) trade.BuyStop(v,hi,_Symbol,lo,tp,ORDER_TIME_GTC,exp,StringFormat("P%d L",lkey));
     }
   if(side<=0 && bid>lo)
     {
      double v=Lots(ORDER_TYPE_SELL,lo,hi), tp=(InpTargetR>0 ? NormalizeDouble(lo-InpTargetR*rg,_Digits) : 0.0);
      if(v>0) trade.SellStop(v,lo,_Symbol,hi,tp,ORDER_TIME_GTC,exp,StringFormat("P%d S",lkey));
     }
  }
void Push(const double v){ int k=ArraySize(g_ranges); ArrayResize(g_ranges,k+1); g_ranges[k]=v; }
void CloseAllOrdersOnly(){ for(int i=OrdersTotal()-1;i>=0;i--){ ulong t=OrderGetTicket(i); if(t>0 && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) trade.OrderDelete(t); } }

void OnTick(){ if(InpStrategy==1) Gotobi(); else PLB(); }
