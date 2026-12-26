// Calyx 2026-12-25: USDJPY Bollinger 80 breakout, raw research EA (RULES.md of USDJPY Bollinger 80 Raw 2026-12-25; YouTube short mln4IsL_rZU).
// M30 closed candle beyond BB(80,2) -> enter with it; exit on a close back inside BB(80,1); flat 16:55 NY (Fri 16:50); entries from 18:30 NY. No stop / target. Fixed lots.
// Server time = UTC (.exm1 copy). New York = UTC-5 / UTC-4 (US DST).
#property strict
#include <Trade/Trade.mqh>
input int    InpPeriod=80;
input double InpOuterDev=2.0;
input double InpInnerDev=1.0;
input double InpLots=1.0;
input int    InpCloseMin=16*60+55;     // New York minutes
input int    InpFriCloseMin=16*60+50;
input int    InpStartMin=18*60+30;
input int    InpSide=0;                // 0 both, 1 long only, -1 short only; 9 = random side per signal (control)
input int    InpSeed=1;
input bool   InpFresh=false;           // true = only the first close beyond the band (sensitivity)
input long   InpMagic=26122501;
CTrade g_t; int g_out=INVALID_HANDLE, g_in=INVALID_HANDLE; datetime g_bar=0;

int NthSunday(int y,int mo,int n){ MqlDateTime s; s.year=y; s.mon=mo; s.day=1; s.hour=0; s.min=0; s.sec=0; datetime t=StructToTime(s); TimeToStruct(t,s); int first=1+(7-s.day_of_week)%7; return first+7*(n-1); }
datetime At(int y,int mo,int d,int h){ MqlDateTime s; s.year=y; s.mon=mo; s.day=d; s.hour=h; s.min=0; s.sec=0; return StructToTime(s); }
datetime NY(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); bool dst = utc>=At(s.year,3,NthSunday(s.year,3,2),7) && utc<At(s.year,11,NthSunday(s.year,11,1),6); return utc + (dst ? -4 : -5)*3600; }
bool Has(ulong &tk,int &side){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol){ tk=k; side = PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1; return true; } } return false; }
// 0 = closed, 1 = open for entries, 2 = past the daily close (force flat)
int Window(datetime utc)
  {
   datetime n=NY(utc); MqlDateTime s; TimeToStruct(n,s); int m=s.hour*60+s.min, wd=s.day_of_week;
   int cl = wd==5 ? InpFriCloseMin : InpCloseMin;
   if(wd==6) return 2;
   if(wd==0) return m>=InpStartMin ? 1 : 2;
   if(m>=cl && m<InpStartMin) return 2;
   if(wd==5 && m>=cl) return 2;
   return 1;
  }
int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); g_t.SetDeviationInPoints(1000); MathSrand(InpSeed);
   g_out=iBands(_Symbol,PERIOD_M30,InpPeriod,0,InpOuterDev,PRICE_CLOSE); g_in=iBands(_Symbol,PERIOD_M30,InpPeriod,0,InpInnerDev,PRICE_CLOSE);
   return (g_out==INVALID_HANDLE || g_in==INVALID_HANDLE) ? INIT_FAILED : INIT_SUCCEEDED; }
void OnTick()
  {
   datetime now=TimeCurrent(); ulong tk; int side;
   int w=Window(now);
   if(w==2){ if(Has(tk,side)) g_t.PositionClose(tk); return; }
   datetime b=iTime(_Symbol,PERIOD_M30,0); if(b==g_bar) return;
   double c1=iClose(_Symbol,PERIOD_M30,1), c2=iClose(_Symbol,PERIOD_M30,2);
   double ou[2],ol[2],iu[1],il[1];
   if(CopyBuffer(g_out,1,1,2,ou)<2 || CopyBuffer(g_out,2,1,2,ol)<2 || CopyBuffer(g_in,1,1,1,iu)<1 || CopyBuffer(g_in,2,1,1,il)<1) return;
   g_bar=b;   // ou[1] = closed candle (shift 1), ou[0] = shift 2
   if(Has(tk,side))
     {
      if((side>0 && c1<iu[0]) || (side<0 && c1>il[0])){ if(!g_t.PositionClose(tk)) { g_bar=0; return; } }
      else return;
     }
   int sig = c1>ou[1] ? 1 : (c1<ol[1] ? -1 : 0);
   if(sig==0) return;
   if(InpFresh && ((sig>0 && c2>ou[0]) || (sig<0 && c2<ol[0]))) return;
   if(InpSide==1 && sig<0) return; if(InpSide==-1 && sig>0) return;
   if(InpSide==9) sig = (MathRand()%2==0) ? 1 : -1;
   bool ok = sig>0 ? g_t.Buy(InpLots,_Symbol) : g_t.Sell(InpLots,_Symbol);
   if(!ok) g_bar=0;
  }
