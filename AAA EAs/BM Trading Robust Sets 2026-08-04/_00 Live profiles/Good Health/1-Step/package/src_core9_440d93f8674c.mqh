#property strict
#property version "1.00"
#property description "Research only (2026-12-04). Noise Area intraday momentum (Zarattini/Aziz/Barbon 2024, RULES.md): 14-day % noise area, HH:00/HH:30 checks, trail max(band,VWAP), reversal, flat 15:55 NY, notional sizing."
#include "FTMO_Trade.mqh"

input int    InpLookbackDays=14;
input int    InpTrailRef=0;              // 0 session VWAP, 1 EMA of M15 closes
input int    InpEmaPeriod=20;
input int    InpSizing=0;                // 0 fixed notional multiple, 1 vol target
input double InpNotionalMult=1.0;
input double InpVolTarget=0.02;
input double InpMaxLeverage=4.0;
input int    InpVolDays=14;
input bool   InpRandomDirection=false;   // control: shadow real rule, random side per trade
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;  // Exness server = UTC
input int    InpDeviationPoints=200;
input long   InpMagic=26120420;
input double InpRiskPercent=0.5;          // Good Health build: risk to the protective stop (opposite band edge); guarded: the guard caps it
input bool   InpAdaptivePortfolioControls=false;   // Good Health build: unused, kept for the installer preset checks

#define NG 12                             // checks 10:00 .. 15:30 NY
CTrade g_tr; int hEma=INVALID_HANDLE;
datetime g_bar=0,g_lastClose=0; int g_tryDay=0,g_day=0,g_shadow=0,g_flip=1,g_posDay=0;
double g_sig[NG],g_up0=0,g_lo0=0,g_mult=0,g_dayBal=0;
long nEnt=0,nRev=0,nTrail=0,nFlat=0,nNoTable=0,nSmall=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}
datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Good Health build: live = broker clock
int NyMin(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.hour*60+d.min;}
int NyDow(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.day_of_week;}
int NyKey(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.year*10000+d.mon*100+d.day;}

int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}
bool CloseAll(){ulong t; if(PosSide(t)==0) return true; return g_tr.PositionClose(t,InpDeviationPoints);}

bool Open(int dir,double price,double stop){   // Good Health build: protective stop at the opposite band edge, sized to the risk budget, capped at the paper notional
   double one=0; if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,price,price*1.01,one)||one<=0) return false;
   double perLot=one*100.0;                                     // notional of 1 lot in account currency
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double cap=MathFloor((g_mult*g_dayBal/perLot)/st+1e-9)*st; cap=MathMin(cap,mx);
   if(cap<mn){nSmall++;return false;}
   double loss=0; if(stop<=0||!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,price,stop,loss)||loss>=0) return false;
   double v=MathFloor(((AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0)/MathAbs(loss))/st+1e-9)*st; v=MathMax(mn,MathMin(v,cap));
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,stop,0,"NAP"):g_tr.Sell(v,_Symbol,0,stop,0,"NAP");
   if(ok){nEnt++;PrintFormat("NA_ENTRY %s px=%.2f lots=%.2f mult=%.3f",dir>0?"buy":"sell",price,v,g_mult);}
   return ok;
}

bool BuildDay(int today){
   int need=(MathMax(InpLookbackDays,InpVolDays)+8)*1440;
   MqlRates r[]; ArraySetAsSeries(r,false); int n=CopyRates(_Symbol,PERIOD_M1,0,need,r); if(n<5000) return false;
   int keys[]; double opn[],last16[],cl[]; bool hasO[]; int cnt[]; int m=0,cur=-1;
   for(int i=0;i<n;i++){
      int dw=NyDow(r[i].time); if(dw<1||dw>5) continue;
      int key=NyKey(r[i].time),mn=NyMin(r[i].time);
      if(key!=cur){cur=key;m++;ArrayResize(keys,m);ArrayResize(opn,m);ArrayResize(last16,m);ArrayResize(hasO,m);ArrayResize(cnt,m);ArrayResize(cl,m*NG);
         keys[m-1]=key;hasO[m-1]=false;cnt[m-1]=0;last16[m-1]=0;for(int s=0;s<NG;s++)cl[(m-1)*NG+s]=EMPTY_VALUE;}
      if(mn==570){opn[m-1]=r[i].open;hasO[m-1]=true;}
      if(mn<960&&mn>=570) last16[m-1]=r[i].close;
      int e=mn+1; if(e>=600&&e<=930&&(e-600)%30==0){int s=(e-600)/30; if(cl[(m-1)*NG+s]==EMPTY_VALUE){cl[(m-1)*NG+s]=r[i].close;cnt[m-1]++;}}
   }
   int ti=-1; for(int j=m-1;j>=0;j--) if(keys[j]==today){ti=j;break;}
   if(ti<2||!hasO[ti]) return false;
   int pj=ti-1; while(pj>=0&&last16[pj]<=0) pj--; if(pj<0) return false;
   double prior=last16[pj];
   double sum[NG]; ArrayInitialize(sum,0); int used=0;
   for(int j=ti-1;j>=0&&used<InpLookbackDays;j--){
      if(!hasO[j]||cnt[j]<NG) continue;
      for(int s=0;s<NG;s++) sum[s]+=MathAbs(cl[j*NG+s]/opn[j]-1.0);
      used++;
   }
   if(used<InpLookbackDays) return false;
   for(int s=0;s<NG;s++) g_sig[s]=sum[s]/used;
   g_up0=MathMax(opn[ti],prior); g_lo0=MathMin(opn[ti],prior);
   g_dayBal=AccountInfoDouble(ACCOUNT_BALANCE); g_mult=InpNotionalMult;
   if(InpSizing==1){
      double rets[]; int k=0; double prev=0;
      for(int j=0;j<ti;j++){ if(last16[j]<=0) continue; if(prev>0){ArrayResize(rets,k+1);rets[k++]=last16[j]/prev-1.0;} prev=last16[j]; }
      if(k<InpVolDays) return false;
      double mu=0,v=0; for(int q=k-InpVolDays;q<k;q++) mu+=rets[q]; mu/=InpVolDays;
      for(int q=k-InpVolDays;q<k;q++) v+=(rets[q]-mu)*(rets[q]-mu); double sd=MathSqrt(v/(InpVolDays-1));
      g_mult=sd>0?MathMin(InpMaxLeverage,InpVolTarget/sd):InpMaxLeverage;
   }
   PrintFormat("NA_TABLE %d open=%.2f prior=%.2f sig10=%.5f sig1530=%.5f mult=%.3f",today,opn[ti],prior,g_sig[0],g_sig[NG-1],g_mult);
   return true;
}

double Vwap(datetime barTime){
   datetime start=barTime-(datetime)((NyMin(barTime)-570)*60);
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,start,barTime,r); if(n<=0) return EMPTY_VALUE;
   double pv=0,vv=0; for(int i=0;i<n;i++){double w=(double)MathMax(1,r[i].tick_volume);pv+=w*(r[i].high+r[i].low+r[i].close)/3.0;vv+=w;}
   return vv>0?pv/vv:EMPTY_VALUE;
}

void OnTick(){
   datetime now=TimeCurrent(); int nm=NyMin(now),today=NyKey(now); ulong t; int side=PosSide(t);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(side!=0&&(nm>=955||today!=g_posDay)&&now-g_lastClose>=60){g_lastClose=now; if(CloseAll()){nFlat++;side=0;g_shadow=0;}}
   if(side==0&&(nm>=955||today!=g_posDay)) g_shadow=0;
   datetime b=iTime(_Symbol,PERIOD_M1,0); if(b<=0||b==g_bar) return; g_bar=b;
   MqlRates r1[]; if(CopyRates(_Symbol,PERIOD_M1,1,1,r1)!=1) return;
   int dw=NyDow(r1[0].time); if(dw<1||dw>5) return;
   int day=NyKey(r1[0].time); if(day!=today) return;
   int e=NyMin(r1[0].time)+1; if(e<600||e>930||(e-600)%30!=0) return;
   if(nm>=955) return;
   int k=(e-600)/30;
   if(g_day!=day&&g_tryDay!=day){g_tryDay=day; if(BuildDay(day)) g_day=day; else nNoTable++;}
   if(g_day!=day) return;
   double c=r1[0].close,up=g_up0*(1+g_sig[k]),lo=g_lo0*(1-g_sig[k]),ref;
   if(InpTrailRef==0) ref=Vwap(r1[0].time); else {double em[1]; ref=CopyBuffer(hEma,0,1,1,em)==1?em[0]:EMPTY_VALUE;}
   if(ref==EMPTY_VALUE) return;
   double tL=MathMax(up,ref),tS=MathMin(lo,ref);
   if(!InpRandomDirection) g_shadow=side;                        // real mode: shadow = actual position
   int s=g_shadow,ns=s;
   if(s==1){ if(c<lo) ns=-1; else if(c<tL) ns=0; }
   else if(s==-1){ if(c>up) ns=1; else if(c>tS) ns=0; }
   else { if(c>tL) ns=1; else if(c<tS) ns=-1; }
   if(ns==s) return;
   if(side!=0){ if(!CloseAll()) return; if(ns==0) nTrail++; else nRev++; side=0; }
   g_shadow=ns;
   if(ns!=0){
      g_flip=InpRandomDirection?(((MathRand()&1)==1)?1:-1):1;
      if(Open(ns*g_flip,c,ns*g_flip>0?lo:up)) g_posDay=day;
   }
}
int OnInit(){
   hEma=iMA(_Symbol,PERIOD_M15,InpEmaPeriod,0,MODE_EMA,PRICE_CLOSE); if(hEma==INVALID_HANDLE) return INIT_FAILED;
   MathSrand(InpSeed); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){PrintFormat("NA_SUMMARY entries=%I64d reversals=%I64d trail=%I64d flat=%I64d notable=%I64d small=%I64d",nEnt,nRev,nTrail,nFlat,nNoTable,nSmall);}
