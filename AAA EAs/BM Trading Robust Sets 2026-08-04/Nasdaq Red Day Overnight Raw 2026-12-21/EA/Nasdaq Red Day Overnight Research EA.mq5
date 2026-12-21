// Calyx research: E8 Nasdaq red-day overnight (RULES.md frozen 2026-12-21). Buy at 18:00 NY after a red cash day, sell 04:00 NY. RESEARCH ONLY.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpRedMode      = 0;      // 0 close < prior close, 1 close < same-day open, 2 every night (control), 3 green (close >= prior close, control)
input int    InpEntryMin     = 1080;   // 18:00 NY
input int    InpExitMin      = 240;    // 04:00 NY
input double InpNotional     = 1.0;    // x balance
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic        = 26122108;

CTrade g_trade;
int g_day = 0; double g_open = 0, g_close = 0, g_prevClose = 0; int g_sigDay = 0; int g_sigDow = -1; bool g_sig = false; datetime g_entry = 0;

datetime MakeUtc(int y,int m,int d,int h){ MqlDateTime v; ZeroMemory(v); v.year=y; v.mon=m; v.day=d; v.hour=h; return StructToTime(v); }
int NthSunday(int y,int m,int n){ MqlDateTime f; TimeToStruct(MakeUtc(y,m,1,0),f); return 1+((7-f.day_of_week)%7)+(n-1)*7; }
int NyOffset(datetime utc){ MqlDateTime p; TimeToStruct(utc,p); datetime a=MakeUtc(p.year,3,NthSunday(p.year,3,2),7),b=MakeUtc(p.year,11,NthSunday(p.year,11,1),6); return (utc>=a && utc<b ? -4 : -5); }
datetime ToNy(datetime server){ datetime utc=server-InpServerUtcOffsetHours*3600; return utc+NyOffset(utc)*3600; }
int NyMin(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.hour*60+t.min; }
int NyKey(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.year*10000+t.mon*100+t.day; }
int NyDow(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.day_of_week; }

bool HasPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); } }

int OnInit(){ g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(100); PrintFormat("E8_SPEC red=%d entry=%d exit=%d notional=%.2f",InpRedMode,InpEntryMin,InpExitMin,InpNotional); return INIT_SUCCEEDED; }

datetime g_lastBar = 0;
void OnBar()   // cash-session bookkeeping on closed M1 bars
  {
   datetime t1=iTime(_Symbol,PERIOD_M1,1); int bm=NyMin(t1), key=NyKey(t1), dow=NyDow(t1);
   if(dow<1 || dow>5 || bm<570 || bm>=960) return;
   if(key!=g_day){ if(g_day!=0 && g_close>0) g_prevClose=g_close; g_day=key; g_open=iOpen(_Symbol,PERIOD_M1,1); g_close=0; }
   g_close=iClose(_Symbol,PERIOD_M1,1);
  }

void OnTick()
  {
   datetime now=TimeCurrent(); datetime b0=iTime(_Symbol,PERIOD_M1,0);
   if(b0!=g_lastBar){ g_lastBar=b0; OnBar(); }
   int m=NyMin(now), key=NyKey(now), dow=NyDow(now);
   if(HasPos())
     {
      if(m>=InpExitMin && m<InpEntryMin && now-g_entry>3600) { CloseAll(); PrintFormat("E8_EXIT"); }
      else if(now-g_entry>36*3600 && dow!=0 && dow!=6) { CloseAll(); PrintFormat("E8_EXIT_FORCED"); }
      return;
     }
   // decide the signal once the cash session is over (first tick at/after 16:00 NY on a weekday)
   if(dow>=1 && dow<=5 && m>=960 && g_day==key && g_sigDay!=key && g_close>0)
     {
      g_sigDay=key; bool red=false;
      if(InpRedMode==0) red=(g_prevClose>0 && g_close<g_prevClose);
      else if(InpRedMode==1) red=(g_close<g_open);
      else if(InpRedMode==2) red=true;
      else red=(g_prevClose>0 && g_close>=g_prevClose);
      g_sig=red; g_sigDow=dow;
      if(red) PrintFormat("E8_SIGNAL day=%d close=%.2f prev=%.2f open=%.2f",key,g_close,g_prevClose,g_open);
     }
   if(!g_sig) return;
   bool entryDay=(key==g_sigDay && dow>=1 && dow<=4) || (g_sigDow==5 && dow==0);
   if(entryDay && m>=InpEntryMin)
     {
      MqlTick k; if(!SymbolInfoTick(_Symbol,k) || k.ask<=0) return;
      double cs=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
      double v=MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpNotional/(k.ask*cs)/st+1e-9)*st; g_sig=false;
      if(v<mn) return; v=NormalizeDouble(MathMin(v,mx),2);
      if(g_trade.Buy(v,_Symbol,0,0,0,"E8")) { g_entry=now; PrintFormat("E8_ENTRY e=%.2f lots=%.2f",k.ask,v); }
      return;
     }
   // drop a signal that could not be filled (holiday closures): past 09:30 NY on a later weekday
   if((key!=g_sigDay && dow>=1 && dow<=5 && m>=570)) g_sig=false;
  }
