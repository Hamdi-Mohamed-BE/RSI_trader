// Calyx research: gold 18:00 NY reopen scalp (RULES.md frozen 2026-12-21). Real-tick tester only. RESEARCH ONLY.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpKPct      = 0.05;   // K = % of the reopen price
input int    InpWindowSec = 120;    // trigger window after the reopen
input int    InpAddSec    = 30;     // add only within this many seconds of the entry
input bool   InpAdd       = true;
input int    InpMaxHoldSec= 75;
input double InpRiskPercent = 1.0;  // % of balance over the distance K (one unit)
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic     = 26122114;

CTrade g_trade;
int g_day=0, g_state=0, g_dir=0, g_attempt=0; double g_p0=0, g_k=0, g_ref=0, g_best=0, g_lots=0; datetime g_t0=0, g_te=0; bool g_added=false; double g_balStart=0;

datetime MakeUtc(int y,int m,int d,int h){ MqlDateTime v; ZeroMemory(v); v.year=y; v.mon=m; v.day=d; v.hour=h; return StructToTime(v); }
int NthSunday(int y,int m,int n){ MqlDateTime f; TimeToStruct(MakeUtc(y,m,1,0),f); return 1+((7-f.day_of_week)%7)+(n-1)*7; }
int NyOffset(datetime utc){ MqlDateTime p; TimeToStruct(utc,p); datetime a=MakeUtc(p.year,3,NthSunday(p.year,3,2),7),b=MakeUtc(p.year,11,NthSunday(p.year,11,1),6); return (utc>=a && utc<b ? -4 : -5); }
datetime ToNy(datetime server){ datetime utc=server-InpServerUtcOffsetHours*3600; return utc+NyOffset(utc)*3600; }
int NyMin(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.hour*60+t.min; }
int NyKey(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.year*10000+t.mon*100+t.day; }
int NyDow(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.day_of_week; }

void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); } }
int CountPos(){ int n=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) n++; } return n; }

double UnitLots(double price)
  {
   double pl=0; if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,price,price-g_k,pl) || pl>=0) return 0;
   double st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/(-pl)/st+1e-9)*st; if(v<mn) return 0; return NormalizeDouble(MathMin(v,mx),2);
  }

bool Open(int dir,double lots,string tag)
  {
   bool ok=(dir>0? g_trade.Buy(lots,_Symbol,0,0,0,tag) : g_trade.Sell(lots,_Symbol,0,0,0,tag));
   MqlTick k; SymbolInfoTick(_Symbol,k);
   if(ok) PrintFormat("GRS_%s dir=%d lots=%.2f bid=%.2f ask=%.2f k=%.2f p0=%.2f",tag,dir,lots,k.bid,k.ask,g_k,g_p0);
   return ok;
  }

int OnInit(){ g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(1000); PrintFormat("GRS_SPEC k=%.3f%% window=%d add=%d/%d hold=%d",InpKPct,InpWindowSec,InpAdd,InpAddSec,InpMaxHoldSec); return INIT_SUCCEEDED; }

void Start(int dir,double mid,datetime now)
  {
   g_lots=UnitLots(mid); if(g_lots<=0){ g_state=9; return; }
   if(!Open(dir,g_lots,g_attempt==0?"ENTRY":"REVERSE")){ g_state=9; return; }
   g_dir=dir; g_ref=mid; g_best=mid; g_te=now; g_added=false; g_attempt++; g_state=2; g_balStart=AccountInfoDouble(ACCOUNT_BALANCE);
  }

void OnTick()
  {
   MqlTick k; if(!SymbolInfoTick(_Symbol,k) || k.bid<=0 || k.ask<=0) return;
   datetime now=k.time; double mid=0.5*(k.bid+k.ask); int m=NyMin(now), key=NyKey(now), dow=NyDow(now);
   if(g_state==0 || key!=g_day)
     {
      if(CountPos()>0 && g_state!=2) CloseAll();
      if(key!=g_day && (dow>=0 && dow<=4) && m>=1080 && m<1083) { g_day=key; g_state=1; g_p0=mid; g_t0=now; g_k=g_p0*InpKPct/100.0; g_attempt=0; PrintFormat("GRS_REOPEN p0=%.2f spread=%.2f",g_p0,k.ask-k.bid); }
      else if(key!=g_day && g_state!=2) { g_state=0; }
      if(g_state!=1) return;
     }
   if(g_state==1)
     {
      if(now-g_t0>InpWindowSec){ g_state=9; return; }
      double d=mid-g_p0; if(MathAbs(d)>=g_k) Start(d>0?1:-1,mid,now);
      return;
     }
   if(g_state==2)
     {
      if(CountPos()==0){ g_state=9; return; }
      if(g_dir>0) g_best=MathMax(g_best,mid); else g_best=MathMin(g_best,mid);
      double fav=g_dir*(mid-g_ref);
      if(InpAdd && !g_added && fav>=g_k && now-g_te<=InpAddSec){ if(Open(g_dir,g_lots,"ADD")) g_added=true; }
      bool trail=(g_dir*(mid-g_best)<=-g_k), timeout=(now-g_te>=InpMaxHoldSec);
      if(trail || timeout)
        {
         CloseAll(); double res=AccountInfoDouble(ACCOUNT_BALANCE)-g_balStart;
         PrintFormat("GRS_EXIT why=%s res=%.2f attempt=%d",trail?"trail":"time",res,g_attempt);
         if(res<0 && g_attempt==1 && CountPos()==0) Start(-g_dir,mid,now); else g_state=9;
        }
     }
  }
