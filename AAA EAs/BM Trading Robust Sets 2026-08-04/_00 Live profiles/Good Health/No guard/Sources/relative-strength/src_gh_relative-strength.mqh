#property strict
#property version "1.00"
#property description "Research only (2026-12-05). Relative Strength (Matteo Conti sheet RELSTRENGTH_V3, RULES.md): USTEC vs US500 beta residual Z at 10:00 NY, stop 0.6 / target 1.0 x avg RTH range, flat 15:58 NY."
#include "CNO_Trade.mqh"

input string InpRefSymbol="US500";
input double InpZ=1.25;
input int    InpSide=0;                  // 0 both, 1 long only, -1 short only
input int    InpMode=0;                  // 0 beta residual, 1 beta fixed 1 (NOBETA), 2 own move (OWNMOVE control)
input int    InpLookbackDays=20;
input double InpStopMult=0.6;
input double InpTargetMult=1.0;
input double InpRiskPercent=1.0;         // % of balance to the stop, rounded UP
input int    InpFlatMinNY=958;           // 15:58 New York
input bool   InpRandomDirection=false;
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;  // tester only; live uses the broker clock
input bool   InpAdaptivePortfolioControls=false;   // Best 1-Step build: unused, kept for the installer preset checks
input int    InpDeviationPoints=200;
input long   InpMagic=26120510;

CTrade g_tr; int g_doneDay=0,g_posDay=0; datetime g_lastClose=0;
string g_ref="";   // Best 1-Step build: broker name of the S&P 500 reference
long nSig=0,nEnt=0,nSkipDay=0,nNoStats=0,nFlat=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
int SrvOffSec(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}
datetime Ny(datetime server){datetime u=server-SrvOffSec();return u-(UsDst(u)?4:5)*3600;}   // Best 1-Step build: live = broker clock
int NyMin(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.hour*60+d.min;}
int NyKey(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.year*10000+d.mon*100+d.day;}
int NyDow(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.day_of_week;}

bool EarlyClose(int key){
   int y=key/10000,m=(key/100)%100,d=key%100; MqlDateTime t={};t.year=y;t.mon=m;t.day=d;MqlDateTime w;TimeToStruct(StructToTime(t),w);
   if(m==12&&d==24) return true;
   if(m==7&&d==3&&w.day_of_week>=1&&w.day_of_week<=4) return true;           // Jul 3 when Jul 4 is a weekday (Tue-Fri)
   if(m==11&&w.day_of_week==5){ // day after Thanksgiving = Friday after the 4th Thursday
      MqlDateTime f={};f.year=y;f.mon=11;f.day=1;MqlDateTime fw;TimeToStruct(StructToTime(f),fw);int firstThu=1+((4-fw.day_of_week+7)%7);
      if(d==firstThu+21+1) return true; }
   return false;
}

int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}

double Lots(int dir,double e,double sl){
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return 0;
   double raw=UR_RiskBudget()/MathAbs(one);   // Best 1-Step no guard: installer budget
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}

int FindTime(const MqlRates &r[],datetime t){int lo=0,hi=ArraySize(r)-1;while(lo<=hi){int m=(lo+hi)/2;if(r[m].time==t)return m;if(r[m].time<t)lo=m+1;else hi=m-1;}return -1;}

// Stats from the last N clean RTH days before today; Z for today at the 10:00 check.
bool Compute(int today,datetime checkBarTime,double &z,double &avgRange,double &beta,double &sig,string &why){
   datetime from=checkBarTime-50*86400;
   MqlRates a[],b[]; ArraySetAsSeries(a,false); ArraySetAsSeries(b,false);
   int na=CopyRates(_Symbol,PERIOD_M1,from,checkBarTime,a), nb=CopyRates(g_ref,PERIOD_M1,from,checkBarTime,b);
   if(na<5000||nb<5000){why="no history";return false;}
   // per day bookkeeping on USTEC
   int keys[]; int cnt[]; int lastMin[]; double hi[],lo[]; int m=0,cur=-1;
   for(int i=0;i<na;i++){int mn=NyMin(a[i].time); if(mn<570||mn>=960) continue; int dw=NyDow(a[i].time); if(dw<1||dw>5) continue; int k=NyKey(a[i].time);
      if(k!=cur){cur=k;m++;ArrayResize(keys,m);ArrayResize(cnt,m);ArrayResize(lastMin,m);ArrayResize(hi,m);ArrayResize(lo,m);keys[m-1]=k;cnt[m-1]=0;hi[m-1]=a[i].high;lo[m-1]=a[i].low;}
      cnt[m-1]++; lastMin[m-1]=mn; hi[m-1]=MathMax(hi[m-1],a[i].high); lo[m-1]=MathMin(lo[m-1],a[i].low);}
   // choose last N clean days before today
   int use[]; int u=0; for(int j=m-1;j>=0&&u<InpLookbackDays;j--){ if(keys[j]>=today) continue; if(cnt[j]>=380&&lastMin[j]>=950&&!EarlyClose(keys[j])){ArrayResize(use,u+1);use[u++]=keys[j];} }
   if(u<InpLookbackDays){why="few clean days";return false;}
   double rs=0; for(int q=0;q<u;q++){for(int j=0;j<m;j++) if(keys[j]==use[q]){rs+=hi[j]-lo[j];break;}} avgRange=rs/u;
   int minKey=use[u-1];
   // matched 1m log returns inside RTH of the chosen days
   double sx=0,sy=0,sxx=0,sxy=0,syy=0; int n=0; double ry[]; double rx[]; ArrayResize(ry,0); ArrayResize(rx,0);
   for(int i=1;i<na;i++){
      int k=NyKey(a[i].time); if(k<minKey||k>=today) continue; int mn=NyMin(a[i].time); if(mn<=570||mn>=960) continue;
      bool ok=false; for(int q=0;q<u;q++) if(use[q]==k){ok=true;break;} if(!ok) continue;
      if(a[i].time-a[i-1].time!=60) continue;
      int jb=FindTime(b,a[i].time); if(jb<1||b[jb].time-b[jb-1].time!=60) continue;
      double y=MathLog(a[i].close/a[i-1].close), x=MathLog(b[jb].close/b[jb-1].close);
      sx+=x;sy+=y;sxx+=x*x;sxy+=x*y;syy+=y*y;n++; ArrayResize(ry,n);ArrayResize(rx,n);ry[n-1]=y;rx[n-1]=x;
   }
   if(n<2000){why="few matched returns";return false;}
   double mx_=sx/n,my_=sy/n,vx=sxx/n-mx_*mx_,cxy=sxy/n-mx_*my_;
   beta=InpMode==1?1.0:(vx>0?cxy/vx:1.0);
   double s1=0,s2=0; for(int q=0;q<n;q++){double e=InpMode==2?ry[q]:ry[q]-beta*rx[q]; s1+=e; s2+=e*e;}
   sig=MathSqrt(MathMax(0,(s2-s1*s1/n)/(n-1)));
   // today's anchor (bar starting 09:29) and check close (bar starting 09:59)
   int ic=FindTime(a,checkBarTime),ia=-1;
   // anchor = last USTEC bar starting before 09:30 today (overnight session) or prior day
   for(int i=na-1;i>=0;i--){ if(a[i].time>=checkBarTime) continue; int k=NyKey(a[i].time),mn=NyMin(a[i].time); if(k==today&&mn>=570) continue; ia=i; break; }
   if(ia<0||ic<0){why="no anchor/check";return false;}
   int ja=-1; for(int j=nb-1;j>=0;j--){ if(b[j].time<=a[ia].time){ja=j;break;} }
   int jc=FindTime(b,a[ic].time); if(ja<0||jc<0){why="ref missing";return false;}
   double rn=MathLog(a[ic].close/a[ia].close), re=MathLog(b[jc].close/b[ja].close);
   double rel=InpMode==2?rn:rn-beta*re;
   z=sig>0?rel/(sig*MathSqrt(30.0)):0;
   PrintFormat("RS_TABLE %d beta=%.4f sig=%.6f n=%d rn=%.5f re=%.5f z=%.3f range=%.2f anchor=%s",today,beta,sig,n,rn,re,z,avgRange,TimeToString(a[ia].time));
   return true;
}

bool RsTakenToday(int key){   // Best 1-Step build: after an EA / terminal restart g_doneDay is lost
   if(!HistorySelect(TimeCurrent()-2*86400,TimeCurrent()+60))return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--){ulong d=HistoryDealGetTicket(i);if(!d)continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic||HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol||HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN)continue;
      if(NyKey((datetime)HistoryDealGetInteger(d,DEAL_TIME))==key)return true;}
   return false;}
bool RsPickRef(){   // Best 1-Step build: the input name first, then common broker names, also with the chart symbol's suffix
   string names[]={"US500","US500.cash","US500cash","US500Cash","SPX500","SP500","USA500","US500m","US500.r","SPX500.cash","US500.f","SPXUSD"};
   string suf=""; int dot=StringFind(_Symbol,"."); if(dot>=0) suf=StringSubstr(_Symbol,dot);
   if(SymbolSelect(InpRefSymbol,true)){g_ref=InpRefSymbol;return true;}
   for(int i=0;i<ArraySize(names);i++){ if(suf!="" && SymbolSelect(names[i]+suf,true)){g_ref=names[i]+suf;return true;} if(SymbolSelect(names[i],true)){g_ref=names[i];return true;} }
   return false;}
void OnTick(){
   datetime now=TimeCurrent(); int nm=NyMin(now),today=NyKey(now); ulong t; int side=PosSide(t);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(side!=0&&(nm>=InpFlatMinNY||(PositionSelectByTicket(t)&&NyKey((datetime)PositionGetInteger(POSITION_TIME))!=today))&&now-g_lastClose>=60) /* Best 1-Step build: restart-safe */{g_lastClose=now; if(g_tr.PositionClose(t,InpDeviationPoints)) nFlat++;}
   if(g_doneDay==today||side!=0) return;
   if(nm<600||nm>=605) return;                                 // check on the first tick of the bar after 10:00 NY (allow 5 min for a late first tick)
   int dw=NyDow(now); if(dw<1||dw>5) return;
   g_doneDay=today;
   if(RsTakenToday(today)) return;   // Best 1-Step build: restart-safe one trade per NY day
   if(EarlyClose(today)){nSkipDay++;return;}
   MqlRates r1[]; if(CopyRates(_Symbol,PERIOD_M1,1,1,r1)!=1) return;
   if(NyKey(r1[0].time)!=today||NyMin(r1[0].time)!=599){nSkipDay++;PrintFormat("RS_SKIP %d check bar missing",today);return;}
   double z,rg,beta,sig; string why;
   if(!Compute(today,r1[0].time,z,rg,beta,sig,why)){nNoStats++;PrintFormat("RS_SKIP %d %s",today,why);return;}
   int dir=z>=InpZ?1:(z<=-InpZ?-1:0); if(dir==0) return; nSig++;
   if(InpRandomDirection) dir=((MathRand()&1)==1)?1:-1;
   if(InpSide!=0&&dir!=InpSide) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS); double e=dir>0?k.ask:k.bid;
   double sl=NormalizeDouble(e-dir*InpStopMult*rg,dg),tp=NormalizeDouble(e+dir*InpTargetMult*rg,dg);
   double v=Lots(dir,e,sl); if(v<=0) return;
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,sl,tp,"RS"):g_tr.Sell(v,_Symbol,0,sl,tp,"RS");
   if(ok){nEnt++;g_posDay=today;PrintFormat("RS_ENTRY %s e=%.2f sl=%.2f tp=%.2f lots=%.2f z=%.3f",dir>0?"buy":"sell",e,sl,tp,v,z);}
}
int OnInit(){ if(!RsPickRef()){ Print("Relative Strength: no S&P 500 symbol found (tried ",InpRefSymbol," and common names); set InpRefSymbol"); return INIT_FAILED; } Print("Relative Strength: reference ",g_ref); MathSrand(InpSeed); return INIT_SUCCEEDED; }
void OnDeinit(const int r){PrintFormat("RS_SUMMARY signals=%I64d entries=%I64d skipday=%I64d nostats=%I64d flat=%I64d",nSig,nEnt,nSkipDay,nNoStats,nFlat);}
