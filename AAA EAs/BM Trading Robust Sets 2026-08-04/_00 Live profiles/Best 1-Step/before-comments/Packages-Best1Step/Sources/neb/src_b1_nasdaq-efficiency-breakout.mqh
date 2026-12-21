#property strict
#property version "1.00"
#property description "Nasdaq Efficiency Breakout (Best 1-Step build of the 2026-12-08 research EA). Algovibes viewer Nasdaq day trade (RULES.md): M5 NY, close vs rising SMA16, 8-bar breakout, ER20>0.40, noise band 14d, 09:40-15:00, stop 2 ATR, trail 3.5 ATR, flat 15:55."
#include "CNO_Trade.mqh"

input int    InpMaPeriod=16;
input int    InpMaMethod=0;               // 0 SMA, 1 EMA
input int    InpBreakBars=8;
input int    InpErPeriod=20;
input double InpErMin=0.40;
input int    InpBandDays=14;
input bool   InpUseBand=true;
input int    InpFirstMin=580;             // signal bar close time, NY minutes (09:40)
input int    InpLastMin=900;              // 15:00
input int    InpFlatMin=955;              // 15:55
input int    InpAtrPeriod=14;
input double InpStopAtr=2.0;
input bool   InpTrail=true;
input double InpTrailAtr=3.5;
input int    InpSides=0;                  // 0 both, 1 long only, -1 short only
input int    InpMaxPerDay=0;              // 0 = no limit
input double InpRiskPercent=1.0;
input bool   InpRandomDirection=false;    // control: same signals, random side
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;   // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks
input int    InpDeviationPoints=200;
input long   InpMagic=26120811;

#define NS 65                              // slots: bar close 09:40 .. 15:00 every 5 min
CTrade g_tr; int hMa=INVALID_HANDLE,hAtr=INVALID_HANDLE;
datetime g_bar=0,g_lastClose=0,g_entryBar=0; int g_tryDay=0,g_day=0,g_tradesDay=0,g_countDay=0,g_dir=0;
double g_sig[NS],g_up0=0,g_lo0=0,g_hh=0,g_ll=0;
long nSig=0,nEnt=0,nFlat=0,nTrailMv=0,nNoTable=0,nFail=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}
datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Best 1-Step build: live = broker clock
int NyMin(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.hour*60+d.min;}
int NyDow(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.day_of_week;}
int NyKey(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.year*10000+d.mon*100+d.day;}

int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}

// noise band table for 'today' from M5 bars (bar close time = open time + 5 min)
bool BuildDay(int today){
   int need=(InpBandDays+10)*300;
   MqlRates r[]; ArraySetAsSeries(r,false); int n=CopyRates(_Symbol,PERIOD_M5,0,need,r); if(n<1000) return false;
   int keys[]; double opn[],last16[],cl[]; bool hasO[]; int cnt[]; int m=0,cur=-1;
   for(int i=0;i<n;i++){
      int dw=NyDow(r[i].time); if(dw<1||dw>5) continue;
      int key=NyKey(r[i].time),mo=NyMin(r[i].time),mc=mo+5;
      if(key!=cur){cur=key;m++;ArrayResize(keys,m);ArrayResize(opn,m);ArrayResize(last16,m);ArrayResize(hasO,m);ArrayResize(cnt,m);ArrayResize(cl,m*NS);
         keys[m-1]=key;hasO[m-1]=false;cnt[m-1]=0;last16[m-1]=0;for(int s=0;s<NS;s++)cl[(m-1)*NS+s]=EMPTY_VALUE;}
      if(mo==570){opn[m-1]=r[i].open;hasO[m-1]=true;}
      if(mo>=570&&mc<=960) last16[m-1]=r[i].close;
      if(mc>=580&&mc<=900&&(mc-580)%5==0){int s=(mc-580)/5; if(cl[(m-1)*NS+s]==EMPTY_VALUE){cl[(m-1)*NS+s]=r[i].close;cnt[m-1]++;}}
   }
   int ti=-1; for(int j=m-1;j>=0;j--) if(keys[j]==today){ti=j;break;}
   if(ti<2||!hasO[ti]) return false;
   int pj=ti-1; while(pj>=0&&last16[pj]<=0) pj--; if(pj<0) return false;
   double sum[NS]; ArrayInitialize(sum,0); int used=0;
   for(int j=ti-1;j>=0&&used<InpBandDays;j--){
      if(!hasO[j]||cnt[j]<NS) continue;
      for(int s=0;s<NS;s++) sum[s]+=MathAbs(cl[j*NS+s]/opn[j]-1.0);
      used++;
   }
   if(used<InpBandDays) return false;
   for(int s=0;s<NS;s++) g_sig[s]=sum[s]/used;
   g_up0=MathMax(opn[ti],last16[pj]); g_lo0=MathMin(opn[ti],last16[pj]);
   return true;
}

double Lots(int dir,double e,double sl){
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return 0;
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double raw=UR_RiskBudget()/MathAbs(one);   // Best 1-Step no guard: installer budget
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}

void Trail(ulong t,int side,const MqlRates &b){
   if(!InpTrail||b.time<g_entryBar) return;
   g_hh=MathMax(g_hh,b.high); g_ll=MathMin(g_ll,b.low);
   double a[1]; if(CopyBuffer(hAtr,0,1,1,a)!=1||a[0]<=0) return;
   if(!PositionSelectByTicket(t)) return;
   double sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP); int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double ns=NormalizeDouble(side>0?g_hh-InpTrailAtr*a[0]:g_ll+InpTrailAtr*a[0],dg);
   if(side>0&&ns>sl+_Point){ if(ns<SymbolInfoDouble(_Symbol,SYMBOL_BID)-SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point&&g_tr.PositionModify(t,ns,tp)) nTrailMv++; }
   if(side<0&&(sl<=0||ns<sl-_Point)){ if(ns>SymbolInfoDouble(_Symbol,SYMBOL_ASK)+SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point&&g_tr.PositionModify(t,ns,tp)) nTrailMv++; }
}

void OnTick(){
   datetime now=TimeCurrent(); int nm=NyMin(now),today=NyKey(now); ulong t=0; int side=PosSide(t);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(side!=0&&(nm>=InpFlatMin||nm<570||(PositionSelectByTicket(t)&&NyKey((datetime)PositionGetInteger(POSITION_TIME))!=today))&&now-g_lastClose>=60) /* Best 1-Step build: restart-safe */{g_lastClose=now; if(g_tr.PositionClose(t,InpDeviationPoints)){nFlat++;side=0;}}
   datetime b=iTime(_Symbol,PERIOD_M5,0); if(b<=0||b==g_bar) return; g_bar=b;
   MqlRates r[]; ArraySetAsSeries(r,true); int need=MathMax(InpBreakBars,InpErPeriod)+3; if(CopyRates(_Symbol,PERIOD_M5,1,need,r)!=need) return;
   if(side!=0){ Trail(t,side,r[0]); return; }
   int dw=NyDow(r[0].time); if(dw<1||dw>5) return;
   int day=NyKey(r[0].time); if(day!=today) return;
   int mc=NyMin(r[0].time)+5; if(mc<InpFirstMin||mc>InpLastMin||nm>=InpFlatMin) return;
   if(g_countDay!=day){g_countDay=day;g_tradesDay=0;}
   if(InpMaxPerDay>0&&g_tradesDay>=InpMaxPerDay) return;
   if(g_day!=day&&g_tryDay!=day){g_tryDay=day; if(BuildDay(day)) g_day=day; else nNoTable++;}
   if(g_day!=day) return;
   double ma[2]; if(CopyBuffer(hMa,0,1,2,ma)!=2) return;             // ma[0]=bar 2, ma[1]=bar 1 (non-series)
   double c=r[0].close,hh=-DBL_MAX,ll=DBL_MAX; for(int i=1;i<=InpBreakBars;i++){hh=MathMax(hh,r[i].high);ll=MathMin(ll,r[i].low);}
   double path=0; for(int i=0;i<InpErPeriod;i++) path+=MathAbs(r[i].close-r[i+1].close);
   double er=path>0?MathAbs(r[0].close-r[InpErPeriod].close)/path:0;
   int s=(mc-580)/5; double up=g_up0*(1+g_sig[s]),lo=g_lo0*(1-g_sig[s]);
   int dir=0;
   if(InpSides>=0&&c>ma[1]&&ma[1]>ma[0]&&c>hh&&er>InpErMin&&(!InpUseBand||c>up)) dir=1;
   else if(InpSides<=0&&c<ma[1]&&ma[1]<ma[0]&&c<ll&&er>InpErMin&&(!InpUseBand||c<lo)) dir=-1;
   if(dir==0) return;
   nSig++;
   if(InpRandomDirection) dir=((MathRand()&1)==1)?1:-1;
   double a[1]; if(CopyBuffer(hAtr,0,1,1,a)!=1||a[0]<=0) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=dir>0?k.ask:k.bid,sl=NormalizeDouble(e-dir*InpStopAtr*a[0],dg),v=Lots(dir,e,sl); if(v<=0) return;
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,sl,0,"VND"):g_tr.Sell(v,_Symbol,0,sl,0,"VND");
   if(ok&&g_tr.ResultRetcode()==TRADE_RETCODE_DONE){nEnt++;g_tradesDay++;g_entryBar=b;g_hh=e;g_ll=e;g_dir=dir;
      PrintFormat("VND_ENTRY %s e=%.2f sl=%.2f atr=%.2f er=%.3f up=%.2f lo=%.2f lots=%.2f",dir>0?"buy":"sell",e,sl,a[0],er,up,lo,v);}
   else nFail++;
}
int OnInit(){
   hMa=iMA(_Symbol,PERIOD_M5,InpMaPeriod,0,InpMaMethod==1?MODE_EMA:MODE_SMA,PRICE_CLOSE); hAtr=iATR(_Symbol,PERIOD_M5,InpAtrPeriod);
   if(hMa==INVALID_HANDLE||hAtr==INVALID_HANDLE) return INIT_FAILED;
   MathSrand(InpSeed); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){PrintFormat("VND_SUMMARY signals=%I64d entries=%I64d flat=%I64d trailmoves=%I64d notable=%I64d fails=%I64d",nSig,nEnt,nFlat,nTrailMv,nNoTable,nFail);}
