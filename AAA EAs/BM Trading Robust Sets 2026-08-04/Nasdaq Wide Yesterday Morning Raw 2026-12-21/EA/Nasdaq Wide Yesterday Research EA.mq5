// Calyx research: E13 Nasdaq wide-yesterday morning long (RULES.md frozen 2026-12-21). RESEARCH ONLY.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpMode         = 0;      // 0 wide only, 1 every morning (control), 2 not wide (control)
input double InpWideMult     = 1.2;    // yesterday range > this x median
input int    InpMedianDays   = 20;
input int    InpEntryMin     = 601;    // 10:01 NY
input int    InpExitMin      = 720;    // 12:00 NY
input double InpNotional     = 1.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic        = 26122113;

CTrade g_trade;
int g_day = 0; double g_hi = 0, g_lo = 0; double g_ranges[]; int g_doneDay = 0; datetime g_lastBar = 0;

datetime MakeUtc(int y,int m,int d,int h){ MqlDateTime v; ZeroMemory(v); v.year=y; v.mon=m; v.day=d; v.hour=h; return StructToTime(v); }
int NthSunday(int y,int m,int n){ MqlDateTime f; TimeToStruct(MakeUtc(y,m,1,0),f); return 1+((7-f.day_of_week)%7)+(n-1)*7; }
int NyOffset(datetime utc){ MqlDateTime p; TimeToStruct(utc,p); datetime a=MakeUtc(p.year,3,NthSunday(p.year,3,2),7),b=MakeUtc(p.year,11,NthSunday(p.year,11,1),6); return (utc>=a && utc<b ? -4 : -5); }
datetime ToNy(datetime server){ datetime utc=server-InpServerUtcOffsetHours*3600; return utc+NyOffset(utc)*3600; }
int NyMin(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.hour*60+t.min; }
int NyKey(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.year*10000+t.mon*100+t.day; }
int NyDow(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.day_of_week; }

bool HasPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); } }

int OnInit(){ g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(100); ArrayResize(g_ranges,0); PrintFormat("E13_SPEC mode=%d mult=%.2f median=%d",InpMode,InpWideMult,InpMedianDays); return INIT_SUCCEEDED; }

void OnBar()   // closed M1 cash bars build each session's high / low; a new session pushes the finished range
  {
   datetime t1=iTime(_Symbol,PERIOD_M1,1); int bm=NyMin(t1), key=NyKey(t1), dow=NyDow(t1);
   if(dow<1 || dow>5 || bm<570 || bm>=960) return;
   if(key!=g_day)
     {
      if(g_day!=0 && g_hi>g_lo){ int n=ArraySize(g_ranges); ArrayResize(g_ranges,n+1); g_ranges[n]=g_hi-g_lo; }
      g_day=key; g_hi=-DBL_MAX; g_lo=DBL_MAX;
     }
   g_hi=MathMax(g_hi,iHigh(_Symbol,PERIOD_M1,1)); g_lo=MathMin(g_lo,iLow(_Symbol,PERIOD_M1,1));
  }

double Median(int from,int count){ double a[]; ArrayResize(a,count); for(int i=0;i<count;i++) a[i]=g_ranges[from+i]; ArraySort(a); return (count%2==1? a[count/2] : 0.5*(a[count/2-1]+a[count/2])); }

void OnTick()
  {
   datetime now=TimeCurrent(); datetime b0=iTime(_Symbol,PERIOD_M1,0);
   if(b0!=g_lastBar){ g_lastBar=b0; OnBar(); }
   int m=NyMin(now), key=NyKey(now), dow=NyDow(now);
   if(HasPos()){ if(m>=InpExitMin || key!=g_doneDay){ CloseAll(); PrintFormat("E13_EXIT"); } return; }
   if(dow<1 || dow>5 || m<InpEntryMin || m>=InpExitMin || g_doneDay==key || g_day!=key) return;
   int n=ArraySize(g_ranges); if(n<InpMedianDays+1) return;
   g_doneDay=key;
   double y=g_ranges[n-1], med=Median(n-1-InpMedianDays,InpMedianDays); bool wide=(y>InpWideMult*med);
   bool go=(InpMode==1) || (InpMode==0 && wide) || (InpMode==2 && !wide);
   if(!go) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k) || k.ask<=0) return;
   double cs=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpNotional/(k.ask*cs)/st+1e-9)*st; if(v<mn) return; v=NormalizeDouble(MathMin(v,mx),2);
   if(g_trade.Buy(v,_Symbol,0,0,0,"E13")) PrintFormat("E13_ENTRY e=%.2f lots=%.2f yr=%.2f med=%.2f",k.ask,v,y,med);
  }
