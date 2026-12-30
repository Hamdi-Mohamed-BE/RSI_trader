// ICT Killzone Sweep - RESEARCH EA (raw test, RULES.md). Never for a live chart.
#property strict
#include <Trade/Trade.mqh>
input int    InpAsiaStartMin=1200;   // 20:00 NY previous evening
input int    InpLonStartMin=120;     // London killzone 02:00 NY
input int    InpLonEndMin=300;       // 05:00 NY
input int    InpNyStartMin=420;      // New York killzone 07:00 NY
input int    InpNyEndMin=600;        // 10:00 NY
input double InpTargetR=2.0;
input double InpRiskUSD=1000.0;
input int    InpExitMin=955;         // 15:55 NY time exit
input int    InpMinAsiaBars=60;
input long   InpMagic=26123001;
CTrade T;
int NthSunday(int y,int m,int n){ MqlDateTime d={}; d.year=y; d.mon=m; d.day=1; datetime t=StructToTime(d); TimeToStruct(t,d); int first=1+(7-d.day_of_week)%7; return first+7*(n-1); }
datetime At(int y,int m,int d,int h){ MqlDateTime s={}; s.year=y; s.mon=m; s.day=d; s.hour=h; return StructToTime(s); }
int NyOff(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); return (utc>=At(s.year,3,NthSunday(s.year,3,2),7) && utc<At(s.year,11,NthSunday(s.year,11,1),6)) ? -4*3600 : -5*3600; }
datetime NyToUtc(datetime ny){ datetime g=ny+5*3600; return ny-NyOff(g); }
int g_day=-1; bool g_ok=false; double g_ahi=0,g_alo=0; datetime g_lastBar=0, g_exitDay=0;
bool g_sh[2],g_sl[2],g_done[2]; double g_xh[2],g_xl[2];
bool HasPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) T.PositionClose(tk); } }
void NewDay(int day, datetime nyMidnight){
   g_day=day; g_ok=false; for(int k=0;k<2;k++){ g_sh[k]=false; g_sl[k]=false; g_done[k]=false; g_xh[k]=0; g_xl[k]=0; }
   datetime a=NyToUtc(nyMidnight-(1440-InpAsiaStartMin)*60), b=NyToUtc(nyMidnight);
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,a,b-1,r); if(n<InpMinAsiaBars) return;
   g_ahi=r[0].high; g_alo=r[0].low; for(int i=1;i<n;i++){ g_ahi=MathMax(g_ahi,r[i].high); g_alo=MathMin(g_alo,r[i].low); }
   g_ok = g_ahi>g_alo; if(g_ok) PrintFormat("ICTK_ASIA day=%s hi=%.2f lo=%.2f bars=%d",TimeToString(nyMidnight,TIME_DATE),g_ahi,g_alo,n);
}
double Lots(double dist){
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(tv<=0||ts<=0||dist<=0) return 0; double per=dist/ts*tv; double v=MathFloor(InpRiskUSD/per/st+1e-9)*st; if(v<mn) return 0; return MathMin(v,mx);
}
void Enter(int k,bool sell,double stop){
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK); double px=sell?bid:ask, dist=MathAbs(px-stop);
   if((sell && stop<=ask) || (!sell && stop>=bid) || dist<=0){ PrintFormat("ICTK_SKIP kz=%d stop beyond price",k); return; }
   double v=Lots(dist); if(v<=0){ PrintFormat("ICTK_SKIP kz=%d lots below minimum",k); return; }
   double tp=sell?px-InpTargetR*dist:px+InpTargetR*dist; double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   bool ok = sell ? T.Sell(v,_Symbol,bid,NormalizeDouble(stop,_Digits),NormalizeDouble(tp,_Digits),k==0?"ICTK LON":"ICTK NY") : T.Buy(v,_Symbol,ask,NormalizeDouble(stop,_Digits),NormalizeDouble(tp,_Digits),k==0?"ICTK LON":"ICTK NY");
   if(ok) PrintFormat("ICTK_ENTRY time=%s kz=%s side=%s price=%.2f stop=%.2f lots=%.2f risk=%.2f",TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),k==0?"LON":"NY",sell?"sell":"buy",px,stop,v,dist/ts*tv*v);
}
int OnInit(){ T.SetExpertMagicNumber(InpMagic); T.SetDeviationInPoints(1000); return INIT_SUCCEEDED; }
void OnTick(){
   datetime now=TimeCurrent(); datetime ny=now+NyOff(now); MqlDateTime s; TimeToStruct(ny,s);
   int day=(int)(ny/86400); int m=s.hour*60+s.min;
   if(m>=InpExitMin && g_exitDay!=day){ g_exitDay=day; CloseAll(); }
   if(s.day_of_week==0||s.day_of_week==6) return;
   if(day!=g_day) NewDay(day,(datetime)day*86400);
   datetime bt=iTime(_Symbol,PERIOD_M5,0); if(bt==g_lastBar) return; g_lastBar=bt;
   if(!g_ok) return;
   MqlRates r[]; if(CopyRates(_Symbol,PERIOD_M5,1,1,r)!=1) return; datetime bny=r[0].time+NyOff(r[0].time); if((int)(bny/86400)!=day) return;
   MqlDateTime bs; TimeToStruct(bny,bs); int bm=bs.hour*60+bs.min;
   for(int k=0;k<2;k++){
      int a=k==0?InpLonStartMin:InpNyStartMin, z=k==0?InpLonEndMin:InpNyEndMin; if(bm<a || bm+5>z || g_done[k]) continue;
      if(r[0].high>g_ahi){ g_sh[k]=true; g_xh[k]=MathMax(g_xh[k],r[0].high); } if(g_sh[k]) g_xh[k]=MathMax(g_xh[k],r[0].high);
      if(r[0].low<g_alo){ if(!g_sl[k]) g_xl[k]=r[0].low; g_sl[k]=true; g_xl[k]=MathMin(g_xl[k],r[0].low); } if(g_sl[k]) g_xl[k]=MathMin(g_xl[k],r[0].low);
      bool inside=r[0].close<g_ahi && r[0].close>g_alo;
      if(!inside) continue;
      if(g_sh[k]){ g_done[k]=true; if(!HasPos()) Enter(k,true,g_xh[k]); else PrintFormat("ICTK_SKIP kz=%d position open",k); }
      else if(g_sl[k]){ g_done[k]=true; if(!HasPos()) Enter(k,false,g_xl[k]); else PrintFormat("ICTK_SKIP kz=%d position open",k); }
   }
}
