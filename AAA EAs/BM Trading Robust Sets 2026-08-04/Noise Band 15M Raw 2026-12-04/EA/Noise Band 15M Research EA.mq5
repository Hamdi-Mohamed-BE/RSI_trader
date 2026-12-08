#property strict
#property version "1.00"
#property description "Research only (2026-12-04). Noise Band 15M (Matteo Conti sheet, RULES.md): 20-day time-of-day noise band, CT clock, 50/25 pts, trail band/EMA20, re-entry max 10, flat 14:30 CT."
#include <Trade/Trade.mqh>

input int    InpAnchorMode=0;            // 0 cash 08:30 open + prior close before 15:00 CT, 1 midnight CT (H24)
input bool   InpTrail=true;
input int    InpMaxEntriesPerDay=10;
input int    InpStopMode=0;              // 0 points, 1 percent of entry price
input double InpStopPts=50.0;
input double InpTargetPts=25.0;
input double InpStopPct=0.20;
input double InpTargetPct=0.10;
input int    InpLookbackDays=20;
input int    InpEmaPeriod=20;
input double InpRiskPercent=1.0;         // % of balance to the stop, rounded UP
input bool   InpRandomDirection=false;   // control
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;  // Exness server = UTC
input int    InpDeviationPoints=100;
input long   InpMagic=26120410;

#define NSLOT 22                          // slot bars closing 09:00 .. 14:15 CT
CTrade g_tr; int hEma=INVALID_HANDLE;
datetime g_bar=0; int g_tryDay=0,g_bandDay=0,g_entryDay=0,g_entries=0;
double g_sig[NSLOT],g_up0=0,g_lo0=0;      // band = anchor +/- sigma
long nEnt=0,nTrail=0,nFlat=0,nNoTable=0,nSkipMax=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
datetime Ct(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?5:6)*3600;}
int CtMin(datetime s){MqlDateTime d;TimeToStruct(Ct(s),d);return d.hour*60+d.min;}
int CtDow(datetime s){MqlDateTime d;TimeToStruct(Ct(s),d);return d.day_of_week;}
int CtKey(datetime s){MqlDateTime d;TimeToStruct(Ct(s),d);return d.year*10000+d.mon*100+d.day;}

bool HasPos(ulong &t,long &side){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;side=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;return true;}}return false;}
double Lots(int dir,double e,double sl){
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return 0;
   double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}
bool Enter(int dir){
   if(InpRandomDirection) dir=((MathRand()&1)==1?1:-1);
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return false;
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS); double e=dir>0?k.ask:k.bid;
   double sd=InpStopMode==0?InpStopPts:e*InpStopPct/100.0, td=InpStopMode==0?InpTargetPts:e*InpTargetPct/100.0;
   double sl=NormalizeDouble(e-dir*sd,dg),tp=NormalizeDouble(e+dir*td,dg);
   double v=Lots(dir,e,sl); if(v<=0) return false;
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,sl,tp,"NB15"):g_tr.Sell(v,_Symbol,0,sl,tp,"NB15");
   if(ok) PrintFormat("NB_ENTRY NB15 %s e=%.2f sl=%.2f tp=%.2f lots=%.2f",dir>0?"buy":"sell",e,sl,tp,v);
   return ok;
}

// Build sigma per slot from the last N complete days before `today`, and today's anchors.
bool BuildTable(int today){
   MqlRates r[]; ArraySetAsSeries(r,false); int n=CopyRates(_Symbol,PERIOD_M15,0,4500,r); if(n<500) return false;
   int keys[]; double opn[],pcl[],lastB15[],lastAny[],cl[]; bool hasO[]; int cnt[]; int m=0,cur=-1;
   for(int i=0;i<n;i++){
      int dw=CtDow(r[i].time); if(dw<1||dw>5) continue;
      int key=CtKey(r[i].time),mn=CtMin(r[i].time);
      if(key!=cur){cur=key;m++;ArrayResize(keys,m);ArrayResize(opn,m);ArrayResize(pcl,m);ArrayResize(lastB15,m);ArrayResize(lastAny,m);ArrayResize(hasO,m);ArrayResize(cnt,m);ArrayResize(cl,m*NSLOT);
         keys[m-1]=key;hasO[m-1]=false;cnt[m-1]=0;lastB15[m-1]=0;lastAny[m-1]=0;for(int s=0;s<NSLOT;s++)cl[(m-1)*NSLOT+s]=EMPTY_VALUE;
         if(InpAnchorMode==1){opn[m-1]=r[i].open;hasO[m-1]=true;}}
      if(InpAnchorMode==0&&mn==510){opn[m-1]=r[i].open;hasO[m-1]=true;}
      if(mn<900) lastB15[m-1]=r[i].close;
      lastAny[m-1]=r[i].close;
      int e=mn+15; if(e>=540&&e<=855&&(e-540)%15==0){int s=(e-540)/15; if(cl[(m-1)*NSLOT+s]==EMPTY_VALUE){cl[(m-1)*NSLOT+s]=r[i].close;cnt[m-1]++;}}
   }
   int ti=-1; for(int j=m-1;j>=0;j--) if(keys[j]==today){ti=j;break;}
   if(ti<1||!hasO[ti]) return false;
   double prior=InpAnchorMode==0?lastB15[ti-1]:lastAny[ti-1]; if(prior<=0) return false;
   double sum[NSLOT]; ArrayInitialize(sum,0); int used=0;
   for(int j=ti-1;j>=0&&used<InpLookbackDays;j--){
      if(!hasO[j]||cnt[j]<NSLOT) continue;
      for(int s=0;s<NSLOT;s++) sum[s]+=MathAbs(cl[j*NSLOT+s]-opn[j]);
      used++;
   }
   if(used<InpLookbackDays) return false;
   for(int s=0;s<NSLOT;s++) g_sig[s]=sum[s]/used;
   g_up0=MathMax(opn[ti],prior); g_lo0=MathMin(opn[ti],prior);
   PrintFormat("NB_TABLE %d open=%.2f prior=%.2f sig0=%.2f sig21=%.2f",today,opn[ti],prior,g_sig[0],g_sig[NSLOT-1]);
   return true;
}

void OnTick(){
   datetime now=TimeCurrent(); int cm=CtMin(now),today=CtKey(now); ulong t; long side;
   bool pos=HasPos(t,side);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(pos&&(cm>=870||today!=g_entryDay)){if(g_tr.PositionClose(t,InpDeviationPoints)) nFlat++; pos=HasPos(t,side);}
   datetime b=iTime(_Symbol,PERIOD_M15,0); if(b<=0||b==g_bar) return; g_bar=b;
   MqlRates r1[]; if(CopyRates(_Symbol,PERIOD_M15,1,1,r1)!=1) return;
   int dw=CtDow(r1[0].time); if(dw<1||dw>5) return;
   int day=CtKey(r1[0].time); if(day!=today) return;            // closed bar must be from today (CT)
   int endm=CtMin(r1[0].time)+15; if(endm<540) return;
   int k=(endm<=855&&(endm-540)%15==0)?(endm-540)/15:-1;
   if(g_bandDay!=day&&g_tryDay!=day){g_tryDay=day; if(BuildTable(day)) g_bandDay=day; else nNoTable++;}
   if(g_bandDay!=day) return;
   int kk=k>=0?k:(endm>855?NSLOT-1:-1); if(kk<0) return;
   double up=g_up0+g_sig[kk],lo=g_lo0-g_sig[kk],c=r1[0].close;
   if(pos&&InpTrail&&cm<870){
      double ema[1]; if(CopyBuffer(hEma,0,1,1,ema)==1){
         bool ex=side>0?c<MathMax(up,ema[0]):c>MathMin(lo,ema[0]);
         if(ex&&g_tr.PositionClose(t,InpDeviationPoints)){nTrail++;pos=HasPos(t,side);}
      }
   }
   if(pos||k<0||cm>=870) return;
   if(g_entryDay!=day){g_entryDay=day;g_entries=0;}
   int dir=0; if(c>up&&c>r1[0].open) dir=1; else if(c<lo&&c<r1[0].open) dir=-1;
   if(dir==0) return;
   if(g_entries>=InpMaxEntriesPerDay){nSkipMax++;return;}
   if(Enter(dir)){g_entries++;nEnt++;}
}
int OnInit(){
   hEma=iMA(_Symbol,PERIOD_M15,InpEmaPeriod,0,MODE_EMA,PRICE_CLOSE); if(hEma==INVALID_HANDLE) return INIT_FAILED;
   MathSrand(InpSeed); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){PrintFormat("NB_SUMMARY entries=%I64d trail=%I64d flat=%I64d notable=%I64d skipmax=%I64d",nEnt,nTrail,nFlat,nNoTable,nSkipMax);}
