// Calyx 2026-12-24: FX time-of-day rules from the tradebydata_en reels (transcripts via saveto.ai), raw research EA. RULES.md of FX Time Of Day Reels Raw 2026-12-24.
// Mode 0 (time window): at InpEntryMin of the chosen clock on the chosen weekdays open InpSide at market, close at InpExitMin. No stop, no target (as in the videos).
// Mode 1 (month-end fix, reel 3): last trading day of the month, the 15-min candle that closes at 16:00 London; at 16:02 London trade against it (green -> sell, red -> buy), close 16:07.
// Server time = UTC (Exness, and the 24 h .exm1 copies). Clocks: 0 UTC (no DST shift), 1 New York (US DST), 2 London (EU DST). Fixed lots, like the videos.
#property strict
#include <Trade/Trade.mqh>
input int    InpMode=0;            // 0 time window, 1 month-end fix fade
input int    InpClock=0;           // 0 UTC, 1 New York, 2 London
input int    InpEntryMin=480;      // minutes after midnight in that clock
input int    InpExitMin=720;
input string InpDays="12345";      // 1 = Monday ... 5 = Friday
input int    InpSide=-1;           // 1 buy, -1 sell (mode 0); 9 = random side per day (control)
input int    InpSeed=1;
input double InpLots=1.0;
input int    InpLateMin=5;         // no entry if the first tick comes this many minutes after the entry time
input double InpStopATR=0;        // 0 = no stop (video rule); K = protective stop K x D1 ATR(14) of the prior day (2026-12-24 profile fit)
input double InpStopPips=0;       // 2026-12-24 Frankfurt fix reel: fixed stop in pips (10 points on 5-digit), 0 = off
input long   InpMagic=26122420;
CTrade g_t; int g_done=-1; int g_atr=INVALID_HANDLE;

int NthSunday(int y,int mo,int n){ MqlDateTime s; s.year=y; s.mon=mo; s.day=1; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); int first=1+(7-s.day_of_week)%7; return first+7*(n-1); }
datetime At(int y,int mo,int d,int h){ MqlDateTime s; s.year=y; s.mon=mo; s.day=d; s.hour=h; s.min=0; s.sec=0; return StructToTime(s); }
int LastSun(int y,int mo){ MqlDateTime s; s.year=y; s.mon=mo; s.day=31; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); return 31-s.day_of_week; }
int Offset(datetime utc)
  {
   MqlDateTime s; TimeToStruct(utc,s);
   if(InpClock==1) return (utc>=At(s.year,3,NthSunday(s.year,3,2),7) && utc<At(s.year,11,NthSunday(s.year,11,1),6)) ? -4*3600 : -5*3600;
   if(InpClock==2) return (utc>=At(s.year,3,LastSun(s.year,3),1) && utc<At(s.year,10,LastSun(s.year,10),1)) ? 3600 : 0;
   return 0;
  }
datetime Loc(datetime utc){ return utc+Offset(utc); }
int Key(datetime t){ MqlDateTime s; TimeToStruct(t,s); return s.year*1000+s.day_of_year; }
int Minute(datetime t){ MqlDateTime s; TimeToStruct(t,s); return s.hour*60+s.min; }
bool Has(ulong &tk,datetime &op){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; op=(datetime)PositionGetInteger(POSITION_TIME); return true; } } return false; }
bool LastTradingDay(datetime loc){ MqlDateTime s; TimeToStruct(loc,s); datetime n=loc+86400; if(s.day_of_week==5) n=loc+3*86400; MqlDateTime x; TimeToStruct(n,x); return x.mon!=s.mon; }   // weekends only (no holiday calendar)
int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_t.SetDeviationInPoints(1000); MathSrand(InpSeed); if(InpStopATR>0) g_atr=iATR(_Symbol,PERIOD_D1,14); return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime now=TimeCurrent(), loc=Loc(now); int m=Minute(loc), dk=Key(loc); ulong tk; datetime op;
   int entry = InpMode==1 ? 16*60+2 : InpEntryMin, ex = InpMode==1 ? 16*60+7 : InpExitMin;
   if(Has(tk,op)){ if(m>=ex || Key(Loc(op))!=dk) g_t.PositionClose(tk); return; }
   if(dk==g_done || m<entry || m>=ex) return;
   g_done=dk; if(m>=entry+InpLateMin) return;
   MqlDateTime s; TimeToStruct(loc,s); if(s.day_of_week<1 || s.day_of_week>5) return;
   int side=InpSide;
   if(InpMode==0){ if(StringFind(InpDays,IntegerToString(s.day_of_week))<0) return; if(InpSide==9) side=(MathRand()%2==0)?1:-1; }
   else
     {
      if(!LastTradingDay(loc)) return;
      MqlRates r[]; ArraySetAsSeries(r,true); if(CopyRates(_Symbol,PERIOD_M15,0,8,r)<8) return;
      side=0; for(int i=0;i<8;i++){ if(Minute(Loc(r[i].time))==15*60+45 && Key(Loc(r[i].time))==dk){ side = r[i].close>r[i].open ? -1 : (r[i].close<r[i].open ? 1 : 0); break; } }
      if(InpSide==9 && side!=0) side=(MathRand()%2==0)?1:-1;
      if(side==0) return;
     }
   double sl=0;
   if(InpStopATR>0){ double a[]; if(CopyBuffer(g_atr,0,1,1,a)<1 || a[0]<=0) return; double px = side>0 ? SymbolInfoDouble(_Symbol,SYMBOL_ASK) : SymbolInfoDouble(_Symbol,SYMBOL_BID);
      sl=NormalizeDouble(px - side*InpStopATR*a[0],_Digits); }
   if(InpStopPips>0){ double px = side>0 ? SymbolInfoDouble(_Symbol,SYMBOL_ASK) : SymbolInfoDouble(_Symbol,SYMBOL_BID); double pip=(_Digits==3||_Digits==5)?10*_Point:_Point;
      sl=NormalizeDouble(px - side*InpStopPips*pip,_Digits); }
   bool ok = side>0 ? g_t.Buy(InpLots,_Symbol,0,sl) : g_t.Sell(InpLots,_Symbol,0,sl);
   if(!ok) g_done=-1;
  }
