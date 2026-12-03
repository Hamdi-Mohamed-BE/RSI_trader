// Calyx research: Fabio NY 30-minute ORB (RULES.md, frozen 2026-12-02). RESEARCH ONLY. Server clock = UTC + InpServerUtcOffsetHours.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpRangeMinutes = 30;     // range = 09:30 + this many minutes (NY)
input int    InpDirections   = 0;      // 0 both, 1 long only
input double InpTargetR      = 1.0;    // 0 = no target
input double InpRiskMoney    = 100.0;  // fixed money risk per trade
input int    InpLastSignalMin= 900;    // last signal bar closes by 15:00 NY
input int    InpFlatMin      = 955;    // flat at 15:55 NY
input bool   InpRandomDirection = false;
input int    InpSeed         = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic        = 26120201;

CTrade g_trade;
int g_day = 0; bool g_done = false; double g_hi = 0, g_lo = 0; bool g_range = false; datetime g_last = 0;

datetime MakeUtc(int y,int m,int d,int h){ MqlDateTime v; ZeroMemory(v); v.year=y; v.mon=m; v.day=d; v.hour=h; return StructToTime(v); }
int NthSunday(int y,int m,int n){ MqlDateTime f; TimeToStruct(MakeUtc(y,m,1,0),f); return 1+((7-f.day_of_week)%7)+(n-1)*7; }
int NyOffset(datetime utc){ MqlDateTime p; TimeToStruct(utc,p); datetime a=MakeUtc(p.year,3,NthSunday(p.year,3,2),7),b=MakeUtc(p.year,11,NthSunday(p.year,11,1),6); return (utc>=a && utc<b ? -4 : -5); }
datetime ToNy(datetime server){ datetime utc=server-InpServerUtcOffsetHours*3600; return utc+NyOffset(utc)*3600; }
int NyMin(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.hour*60+t.min; }
int NyKey(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.year*10000+t.mon*100+t.day; }
int NyDow(datetime s){ MqlDateTime t; TimeToStruct(ToNy(s),t); return t.day_of_week; }

bool HasPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) g_trade.PositionClose(t); } }

double Lots(ENUM_ORDER_TYPE type,double entry,double sl)
  {
   double pl=0; if(!OrderCalcProfit(type,_Symbol,1.0,entry,sl,pl) || pl>=0) return 0;
   double st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(InpRiskMoney/(-pl)/st+1e-9)*st; if(v<mn) return 0; return NormalizeDouble(MathMin(v,mx),2);
  }

int OnInit(){ g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(50); MathSrand(InpSeed); return INIT_SUCCEEDED; }

void OnTick()
  {
   datetime now=TimeCurrent(); int m=NyMin(now);
   if(HasPos() && m>=InpFlatMin) { CloseAll(); return; }
   datetime b0=iTime(_Symbol,PERIOD_M5,0); if(b0<=0 || b0==g_last) return; g_last=b0;
   datetime t1=iTime(_Symbol,PERIOD_M5,1); int dow=NyDow(t1); if(dow<1 || dow>5) return;
   int key=NyKey(t1); if(key!=g_day){ g_day=key; g_done=false; g_range=false; g_hi=-DBL_MAX; g_lo=DBL_MAX; }
   int bm=NyMin(t1), cm=bm+5, endR=570+InpRangeMinutes;
   if(bm>=570 && cm<=endR){ g_hi=MathMax(g_hi,iHigh(_Symbol,PERIOD_M5,1)); g_lo=MathMin(g_lo,iLow(_Symbol,PERIOD_M5,1)); if(cm==endR) g_range=(g_hi>g_lo); return; }
   if(!g_range || g_done || cm<=endR || cm>InpLastSignalMin || HasPos()) return;
   double c=iClose(_Symbol,PERIOD_M5,1); int dir=0;
   if(c>g_hi) dir=1; else if(c<g_lo) dir=-1;
   if(dir==0) return;
   g_done=true;
   if(InpRandomDirection) dir=((MathRand()&1)==1?1:-1);
   if(InpDirections==1 && dir<0) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return;
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=(dir>0?k.ask:k.bid), sl=NormalizeDouble(dir>0?g_lo:g_hi,dg), risk=MathAbs(e-sl);
   if((dir>0 && sl>=e) || (dir<0 && sl<=e) || risk<=0) return;
   double tp=(InpTargetR>0?NormalizeDouble(e+dir*InpTargetR*risk,dg):0.0);
   double v=Lots(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,e,sl); if(v<=0) return;
   if(dir>0) g_trade.Buy(v,_Symbol,0,sl,tp,"FABIO"); else g_trade.Sell(v,_Symbol,0,sl,tp,"FABIO");
  }
