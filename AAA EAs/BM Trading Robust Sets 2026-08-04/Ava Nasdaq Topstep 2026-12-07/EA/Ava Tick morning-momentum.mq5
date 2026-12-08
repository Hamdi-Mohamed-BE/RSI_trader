#property strict
#property version "1.00"
#property description "Research only (2026-12-04). Twin Continuation (Matteo Conti PDF, RULES.md): 6h swing breakout + 10m morning momentum, CT clock, one position at a time."
// ===== RESEARCH COPY 2026-12-07 (Ava Nasdaq Topstep): round every order price to the symbol tick size. NEVER attach to a live chart. =====
double CalyxTickRound(const string sym,const double p)
  {
   double ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE); int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   if(p<=0.0 || ts<=0.0) return p;
   return NormalizeDouble(MathRound(p/ts)*ts,dg);
  }
bool CalyxTickOrderSend(const MqlTradeRequest &q,MqlTradeResult &res)
  {
   MqlTradeRequest r=q; string s=(r.symbol=="" ? _Symbol : r.symbol);
   if((r.action==TRADE_ACTION_DEAL || r.action==TRADE_ACTION_PENDING) && r.position==0)   // owner 2026-12-07: "just use 1 micro contract or 1 contract"
      r.volume=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN);
   r.price=CalyxTickRound(s,r.price); r.sl=CalyxTickRound(s,r.sl); r.tp=CalyxTickRound(s,r.tp); r.stoplimit=CalyxTickRound(s,r.stoplimit);
   if(r.action==TRADE_ACTION_SLTP && r.position>0 && PositionSelectByTicket(r.position)
      && MathAbs(PositionGetDouble(POSITION_SL)-r.sl)<1e-9 && MathAbs(PositionGetDouble(POSITION_TP)-r.tp)<1e-9)
     { ZeroMemory(res); res.retcode=TRADE_RETCODE_DONE; return true; }   // the rounded stop equals the current one: nothing to change
   return OrderSend(r,res);
  }
#define OrderSend CalyxTickOrderSend
#include <Trade/Trade.mqh>

input bool   InpSwing=true;
input bool   InpMomentum=true;
input int    InpSizeMode=0;              // 0 fixed lots, 1 % risk to the stop (rounded UP)
input double InpLots=1.0;
input double InpRiskPercent=1.0;
input bool   InpRandomDirection=false;   // control
input int    InpSeed=1;
input double InpMomStopPts=75.0;
input double InpTargetATR=2.0;
input double InpRangeMult=2.0;
input int    InpRangeSessions=50;
input int    InpServerUtcOffsetHours=0;  // Exness server = UTC
input int    InpDeviationPoints=100;
input long   InpMagic=26120401;          // swing; momentum = +1

CTrade g_tr; int hEma=INVALID_HANDLE,hAtr10=INVALID_HANDLE,hAtr15=INVALID_HANDLE;
datetime g_m15=0,g_m10=0; int g_momDay=0;
bool aL=false,aS=false; double lvL=0,lvS=0,stL=0,stS=0,tdL=0,tdS=0; bool g_filtered=false;
long nSw=0,nMom=0,nFilt=0,nSkipStop=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
datetime Ct(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?5:6)*3600;}
int CtMin(datetime s){MqlDateTime d;TimeToStruct(Ct(s),d);return d.hour*60+d.min;}
int CtDow(datetime s){MqlDateTime d;TimeToStruct(Ct(s),d);return d.day_of_week;}
long BlockId(datetime s){long c=(long)Ct(s)-17*3600;return c>=0?c/21600:-((-c+21599)/21600);}
int SessKey(datetime s){MqlDateTime d;TimeToStruct(Ct(s)+7*3600,d);return d.year*10000+d.mon*100+d.day;}   // 17:00 CT starts the next day's session

bool HasPos(ulong &t,long &mg){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;long m=PositionGetInteger(POSITION_MAGIC);if(m==InpMagic||m==InpMagic+1){t=k;mg=m;return true;}}return false;}
double Lots(int dir,double e,double sl){
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(InpSizeMode==0) return MathMax(mn,MathMin(mx,MathRound(InpLots/st)*st));
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return 0;
   double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}
bool Enter(int dir,double slDist,double tpDist,long magic,string tag){
   if(InpRandomDirection) dir=((MathRand()&1)==1?1:-1);
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return false;
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS); double e=dir>0?k.ask:k.bid;
   double sl=NormalizeDouble(e-dir*slDist,dg),tp=tpDist>0?NormalizeDouble(e+dir*tpDist,dg):0.0;
   double v=Lots(dir,e,sl); if(v<=0) return false;
   g_tr.SetExpertMagicNumber((ulong)magic);
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,sl,tp,tag):g_tr.Sell(v,_Symbol,0,sl,tp,tag);
   if(ok) PrintFormat("TC_ENTRY %s %s e=%.2f sl=%.2f tp=%.2f lots=%.2f",tag,dir>0?"buy":"sell",e,sl,tp,v);
   return ok;
}

// ---- 6h candles + sessions from H1
int Build(double &bh[],double &bl[]){
   MqlRates r[]; ArraySetAsSeries(r,false); int n=CopyRates(_Symbol,PERIOD_H1,0,400,r); if(n<50) return 0;
   ArrayResize(bh,0);ArrayResize(bl,0); long cur=LONG_MIN; int m=0;
   for(int i=0;i<n;i++){long b=BlockId(r[i].time);if(b!=cur){cur=b;m++;ArrayResize(bh,m);ArrayResize(bl,m);bh[m-1]=r[i].high;bl[m-1]=r[i].low;}else{bh[m-1]=MathMax(bh[m-1],r[i].high);bl[m-1]=MathMin(bl[m-1],r[i].low);}}
   MqlTick k; if(SymbolInfoTick(_Symbol,k)&&m>0){bh[m-1]=MathMax(bh[m-1],k.bid);bl[m-1]=MathMin(bl[m-1],k.bid);}
   return m;
}
bool RangeFiltered(){
   MqlRates r[]; ArraySetAsSeries(r,false); int n=CopyRates(_Symbol,PERIOD_H1,0,1600,r); if(n<100) return false;
   double sh[],sl[]; int key=-1,m=0; ArrayResize(sh,0);ArrayResize(sl,0);
   for(int i=0;i<n;i++){int k=SessKey(r[i].time);if(k!=key){key=k;m++;ArrayResize(sh,m);ArrayResize(sl,m);sh[m-1]=r[i].high;sl[m-1]=r[i].low;}else{sh[m-1]=MathMax(sh[m-1],r[i].high);sl[m-1]=MathMin(sl[m-1],r[i].low);}}
   // last element = current session; prior = m-2; average over the 50 sessions ending with the prior one
   if(m<InpRangeSessions+2) return false;
   double sum=0; for(int j=m-1-InpRangeSessions;j<=m-2;j++) sum+=sh[j]-sl[j];
   double prior=sh[m-2]-sl[m-2]; return prior>InpRangeMult*sum/InpRangeSessions;
}
void Arm(){
   aL=aS=false; double bh[],bl[]; int n=Build(bh,bl); if(n<10) return;
   double a[1]; if(CopyBuffer(hAtr15,0,1,1,a)!=1||a[0]<=0) return;
   int lastHi=-1,lastLo=-1,lastHiAny=-1,lastLoAny=-1;
   for(int i=n-5;i>=3;i--){   // complete swing: i+3 <= n-2
      bool hi=true,lo=true; for(int k=1;k<=3;k++){if(!(bh[i]>bh[i-k]&&bh[i]>bh[i+k]))hi=false;if(!(bl[i]<bl[i-k]&&bl[i]<bl[i+k]))lo=false;}
      if(hi&&lastHiAny<0) lastHiAny=i; if(lo&&lastLoAny<0) lastLoAny=i;
      if(hi&&lastHi<0){bool un=true;for(int j=i+1;j<n;j++)if(bh[j]>=bh[i]){un=false;break;}if(un)lastHi=i;}
      if(lo&&lastLo<0){bool un=true;for(int j=i+1;j<n;j++)if(bl[j]<=bl[i]){un=false;break;}if(un)lastLo=i;}
   }
   if(lastHi>=0&&lastLoAny>=0&&bl[lastLoAny]<bh[lastHi]){aL=true;lvL=bh[lastHi];stL=bl[lastLoAny];tdL=InpTargetATR*a[0];}
   if(lastLo>=0&&lastHiAny>=0&&bh[lastHiAny]>bl[lastLo]){aS=true;lvS=bl[lastLo];stS=bh[lastHiAny];tdS=InpTargetATR*a[0];}
}
double Osc(int shift){   // EMA3 of (close-EMA21)/(3*ATR14)*100 on M10, value at bar `shift`
   int N=40; double e[],at[],c[]; ArraySetAsSeries(e,true);ArraySetAsSeries(at,true);ArraySetAsSeries(c,true);
   if(CopyBuffer(hEma,0,shift,N,e)!=N||CopyBuffer(hAtr10,0,shift,N,at)!=N||CopyClose(_Symbol,PERIOD_M10,shift,N,c)!=N) return EMPTY_VALUE;
   double o=EMPTY_VALUE; for(int i=N-1;i>=0;i--){if(at[i]<=0) return EMPTY_VALUE;double raw=(c[i]-e[i])/(3.0*at[i])*100.0;o=(o==EMPTY_VALUE?raw:0.5*raw+0.5*o);}
   return o;
}

void OnTick(){
   datetime now=TimeCurrent(); int cm=CtMin(now),dow=CtDow(now); ulong t; long mg;
   bool pos=HasPos(t,mg);
   if(pos){
      if(mg==InpMagic&&cm>=945&&cm<1020){g_tr.PositionClose(t,InpDeviationPoints);pos=HasPos(t,mg);}
      else if(mg==InpMagic+1&&cm>=890&&cm<1020){g_tr.PositionClose(t,InpDeviationPoints);pos=HasPos(t,mg);}
   }
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol);
   // 15m re-arm
   datetime b15=iTime(_Symbol,PERIOD_M15,0);
   if(InpSwing&&b15>0&&b15!=g_m15){g_m15=b15;Arm();g_filtered=RangeFiltered();}
   // swing virtual stops (orders live 17:00 -> 15:30 CT)
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return;
   bool live=!(cm>=930&&cm<1020)&&dow>=0;
   if(InpSwing&&live){
      if(aL&&k.ask>=lvL){aL=false; if(g_filtered) nFilt++; else if(!pos){ if(stL<k.ask){if(Enter(1,k.ask-stL,tdL,InpMagic,"TC_SW")){nSw++;pos=true;}} else nSkipStop++; }}
      if(aS&&k.bid<=lvS){aS=false; if(g_filtered) nFilt++; else if(!pos){ if(stS>k.bid){if(Enter(-1,stS-k.bid,tdS,InpMagic,"TC_SW")){nSw++;pos=true;}} else nSkipStop++; }}
   }
   // morning momentum on closed 10m bars ending 08:40-09:30 CT
   datetime b10=iTime(_Symbol,PERIOD_M10,0);
   if(InpMomentum&&b10>0&&b10!=g_m10){
      g_m10=b10; datetime t1=iTime(_Symbol,PERIOD_M10,1); int endm=CtMin(t1)+10; int d1=CtDow(t1);
      MqlDateTime dd; TimeToStruct(Ct(t1),dd); int key=dd.year*10000+dd.mon*100+dd.day;
      if(d1>=1&&d1<=5&&endm>=520&&endm<=570&&key!=g_momDay){
         double o1=Osc(1),o2=Osc(2); int dir=0;
         if(o1!=EMPTY_VALUE&&o2!=EMPTY_VALUE){if(o2<=100&&o1>100)dir=1;else if(o2>=-100&&o1<-100)dir=-1;}
         if(dir!=0){g_momDay=key; if(!pos&&Enter(dir,InpMomStopPts,0,InpMagic+1,"TC_MOM")) nMom++;}
      }
   }
}
int OnInit(){
   hEma=iMA(_Symbol,PERIOD_M10,21,0,MODE_EMA,PRICE_CLOSE);hAtr10=iATR(_Symbol,PERIOD_M10,14);hAtr15=iATR(_Symbol,PERIOD_M15,14);
   if(hEma==INVALID_HANDLE||hAtr10==INVALID_HANDLE||hAtr15==INVALID_HANDLE) return INIT_FAILED;
   MathSrand(InpSeed); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){PrintFormat("TC_SUMMARY swing=%I64d mom=%I64d filtered=%I64d skip_stop=%I64d",nSw,nMom,nFilt,nSkipStop);}
