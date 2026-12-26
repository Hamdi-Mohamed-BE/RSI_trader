// Calyx research: ORB + yesterday sweep reel (Dha86q0OFJG, RULES.md frozen 2026-12-26). RESEARCH ONLY. Server clock = UTC + InpServerUtcOffsetHours.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input bool   InpBase        = true;   // 30-min ORB long in uptrend
input bool   InpSweep       = true;   // yesterday low / high sweep trades
input double InpTargetR     = 1.0;
input double InpRiskPercent = 1.0;
input int    InpTrendSMA    = 50;     // D1 SMA, 0 = no trend filter
input bool   InpRandomDirection = false;
input int    InpSeed        = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic       = 26122600;

CTrade g_trade; int g_sma = INVALID_HANDLE;
int g_day = 0; double g_hi, g_lo, g_dhi, g_dlo, g_yh = 0, g_yl = 0; bool g_range = false, g_base = false, g_swl = false, g_swh = false, g_have_y = false; datetime g_last = 0;

datetime MakeUtc(int y,int m,int d,int h){ MqlDateTime v; ZeroMemory(v); v.year=y; v.mon=m; v.day=d; v.hour=h; return StructToTime(v); }
int NthSunday(int y,int m,int n){ MqlDateTime f; TimeToStruct(MakeUtc(y,m,1,0),f); return 1+((7-f.day_of_week)%7)+(n-1)*7; }
int NyOffset(datetime utc){ MqlDateTime p; TimeToStruct(utc,p); datetime a=MakeUtc(p.year,3,NthSunday(p.year,3,2),7),b=MakeUtc(p.year,11,NthSunday(p.year,11,1),6); return (utc>=a && utc<b ? -4 : -5); }
datetime ToNy(datetime s){ datetime utc=s-InpServerUtcOffsetHours*3600; return utc+NyOffset(utc)*3600; }
int NyMin(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.hour*60+t.min; }
int NyKey(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.year*10000+t.mon*100+t.day; }
int NyDow(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.day_of_week; }

void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)>=InpMagic && PositionGetInteger(POSITION_MAGIC)<=InpMagic+3) g_trade.PositionClose(t); } }
bool AnyPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)>=InpMagic && PositionGetInteger(POSITION_MAGIC)<=InpMagic+3) return true; } return false; }

double Lots(ENUM_ORDER_TYPE type,double entry,double sl)
  {
   double pl=0; if(!OrderCalcProfit(type,_Symbol,1.0,entry,sl,pl) || pl>=0) return 0;
   double st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/(-pl)/st+1e-9)*st; if(v<mn) return 0; return NormalizeDouble(MathMin(v,mx),2);
  }

bool Enter(int dir,double sl_level,int slot,string tag)
  {
   if(InpRandomDirection){ int d2=((MathRand()&1)==1?1:-1); if(d2!=dir){ MqlTick q; SymbolInfoTick(_Symbol,q); double e0=(dir>0?q.ask:q.bid); sl_level=e0+(e0-sl_level); dir=d2; } }
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return false; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=(dir>0?k.ask:k.bid), sl=NormalizeDouble(sl_level,dg), risk=MathAbs(e-sl);
   if((dir>0 && sl>=e) || (dir<0 && sl<=e) || risk<=0) return false;
   double tp=NormalizeDouble(e+dir*InpTargetR*risk,dg); double v=Lots(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,e,sl); if(v<=0) return false;
   g_trade.SetExpertMagicNumber(InpMagic+slot);
   bool ok=(dir>0?g_trade.Buy(v,_Symbol,0,sl,tp,tag):g_trade.Sell(v,_Symbol,0,sl,tp,tag));
   if(ok) PrintFormat("OSW_ENTRY %s dir=%d e=%.2f sl=%.2f tp=%.2f",tag,dir,e,sl,tp); return ok;
  }

int OnInit(){ g_trade.SetDeviationInPoints(50); MathSrand(InpSeed); if(InpTrendSMA>0) g_sma=iMA(_Symbol,PERIOD_D1,InpTrendSMA,0,MODE_SMA,PRICE_CLOSE);
   PrintFormat("OSW_SPEC base=%d sweep=%d target=%.2f sma=%d random=%d",InpBase,InpSweep,InpTargetR,InpTrendSMA,InpRandomDirection); return INIT_SUCCEEDED; }

bool Uptrend(){ if(InpTrendSMA<=0) return true; double b[1]; if(CopyBuffer(g_sma,0,1,1,b)!=1) return false; return iClose(_Symbol,PERIOD_D1,1)>b[0]; }

void OnTick()
  {
   datetime now=TimeCurrent(); int m=NyMin(now);
   if(m>=955 && m<1080 && AnyPos()) CloseAll();
   datetime b0=iTime(_Symbol,PERIOD_M5,0); if(b0<=0 || b0==g_last) return; g_last=b0;
   datetime t1=iTime(_Symbol,PERIOD_M5,1); int dow=NyDow(t1); if(dow<1 || dow>5) return;
   int key=NyKey(t1);
   if(key!=g_day)
     {
      if(g_day!=0 && g_dhi>g_dlo){ g_yh=g_dhi; g_yl=g_dlo; g_have_y=true; }
      g_day=key; g_range=false; g_base=false; g_swl=false; g_swh=false; g_hi=-DBL_MAX; g_lo=DBL_MAX; g_dhi=-DBL_MAX; g_dlo=DBL_MAX;
     }
   int bm=NyMin(t1), cm=bm+5; if(bm<570 || cm>960) return;     // regular session bars only
   double h=iHigh(_Symbol,PERIOD_M5,1), l=iLow(_Symbol,PERIOD_M5,1), c=iClose(_Symbol,PERIOD_M5,1);
   g_dhi=MathMax(g_dhi,h); g_dlo=MathMin(g_dlo,l);
   if(cm<=600){ g_hi=MathMax(g_hi,h); g_lo=MathMin(g_lo,l); if(cm==600) g_range=(g_hi>g_lo); }
   if(cm>955) return;
   if(InpSweep && g_have_y)
     {
      if(!g_swl && l<g_yl && c>g_yl){ g_swl=true; Enter(1,g_dlo,2,"SWEEP_LOW"); }
      if(!g_swh && h>g_yh && c<g_yh){ g_swh=true; Enter(-1,g_dhi,3,"SWEEP_HIGH"); }
     }
   if(InpBase && g_range && !g_base && cm>600 && c>g_hi){ g_base=true; if(Uptrend()) Enter(1,g_lo,1,"ORB"); }
  }
