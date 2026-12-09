#property strict
#property version "1.00"
#property description "Research only (2026-12-08). Strategy 1 = VWAP Trend (Zarattini/Aziz 2023), strategy 2 = 5-minute ORB (Zarattini/Aziz 2023). RULES.md."
#include <Trade/Trade.mqh>

input int    InpStrategy=1;              // 1 VWAP trend, 2 ORB 5-minute
input int    InpVwapTf=1;                // VWAP decision candle in minutes (1 or 5)
input double InpNotionalMult=1.0;        // VWAP: notional x balance
input double InpRiskPercent=1.0;         // ORB: % of balance to the stop
input double InpMaxLeverage=4.0;         // ORB: notional cap x balance
input double InpTargetR=10.0;            // ORB: target in R
input int    InpFlatMinNY=955;           // 15:55 New York
input bool   InpRandomDirection=false;   // control: random side
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;  // Exness server = UTC
input int    InpDeviationPoints=200;
input long   InpMagic=26120820;

CTrade g_tr; datetime g_bar=0,g_lastClose=0; int g_shadow=0,g_flip=1,g_orbDay=0,g_posDay=0;
long nEnt=0,nRev=0,nFlat=0,nSmall=0,nDoji=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
datetime Ny(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?4:5)*3600;}
int NyMin(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.hour*60+d.min;}
int NyDow(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.day_of_week;}
int NyKey(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.year*10000+d.mon*100+d.day;}

int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}
bool CloseAll(){ulong t; if(PosSide(t)==0) return true; return g_tr.PositionClose(t,InpDeviationPoints);}
double Step(double v){double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   v=MathMin(MathFloor(v/st+1e-9)*st,mx); return v<mn?0:v;}
double NotionalPerLot(double price){double one=0; if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,price,price*1.01,one)||one<=0) return 0; return one*100.0;}

double Vwap(datetime lastBarTime){
   datetime start=lastBarTime-(datetime)((NyMin(lastBarTime)-570)*60);
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,start,lastBarTime,r); if(n<=0) return EMPTY_VALUE;
   double pv=0,vv=0; for(int i=0;i<n;i++){ if(NyKey(r[i].time)!=NyKey(lastBarTime)||NyMin(r[i].time)<570) continue; double w=(double)MathMax(1,r[i].tick_volume);pv+=w*(r[i].high+r[i].low+r[i].close)/3.0;vv+=w;}
   return vv>0?pv/vv:EMPTY_VALUE;
}

void VwapTick(datetime now,int nm,int today,int side){
   datetime b=iTime(_Symbol,PERIOD_M1,0); if(b<=0||b==g_bar) return; g_bar=b;
   MqlRates r1[]; if(CopyRates(_Symbol,PERIOD_M1,1,1,r1)!=1) return;
   if(NyKey(r1[0].time)!=today) return;
   int e=NyMin(r1[0].time)+1;                                   // candle end minute
   if(e<571||e>=InpFlatMinNY||nm>=InpFlatMinNY) return;
   if((e-570)%InpVwapTf!=0) return;                             // decide only on InpVwapTf-minute candle closes
   double c=r1[0].close,v=Vwap(r1[0].time); if(v==EMPTY_VALUE) return;
   int want=c>v?1:(c<v?-1:0);
   if(!InpRandomDirection) g_shadow=side;
   if(want==0||want==g_shadow) return;
   if(side!=0){ if(!CloseAll()) return; nRev++; }
   g_shadow=want; g_flip=InpRandomDirection?(((MathRand()&1)==1)?1:-1):1;
   int dir=want*g_flip; MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; double px=dir>0?k.ask:k.bid;
   double per=NotionalPerLot(px); if(per<=0) return; double vol=Step(InpNotionalMult*AccountInfoDouble(ACCOUNT_BALANCE)/per); if(vol<=0){nSmall++;return;}
   if(dir>0?g_tr.Buy(vol,_Symbol,0,0,0,"VWAP"):g_tr.Sell(vol,_Symbol,0,0,0,"VWAP")){nEnt++;g_posDay=today;}
}

void OrbTick(datetime now,int nm,int today,int side){
   if(side!=0||g_orbDay==today) return;
   if(nm<575||nm>=600) return;                                   // first tick at / after 09:35 (25 min grace)
   g_orbDay=today;
   MqlRates r[]; if(CopyRates(_Symbol,PERIOD_M5,1,1,r)!=1) return;
   if(NyKey(r[0].time)!=today||NyMin(r[0].time)!=570){PrintFormat("ORB_SKIP %d first candle missing",today);return;}
   int dir=r[0].close>r[0].open?1:(r[0].close<r[0].open?-1:0); if(dir==0){nDoji++;return;}
   if(InpRandomDirection) dir=((MathRand()&1)==1)?1:-1;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=dir>0?k.ask:k.bid, sl=dir>0?r[0].low:r[0].high;
   if((dir>0&&sl>=k.bid)||(dir<0&&sl<=k.ask)){PrintFormat("ORB_SKIP %d stop already passed",today);return;}
   double R=MathAbs(e-sl), tp=NormalizeDouble(e+dir*InpTargetR*R,dg); sl=NormalizeDouble(sl,dg);
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return;
   double bal=AccountInfoDouble(ACCOUNT_BALANCE),per=NotionalPerLot(e); if(per<=0) return;
   double vol=Step(MathMin(bal*InpRiskPercent/100.0/MathAbs(one),InpMaxLeverage*bal/per)); if(vol<=0){nSmall++;return;}
   if(dir>0?g_tr.Buy(vol,_Symbol,0,sl,tp,"ORB"):g_tr.Sell(vol,_Symbol,0,sl,tp,"ORB")){nEnt++;g_posDay=today;PrintFormat("ORB_ENTRY %s e=%.2f sl=%.2f tp=%.2f lots=%.2f capped=%d",dir>0?"buy":"sell",e,sl,tp,vol,(int)(bal*InpRiskPercent/100.0/MathAbs(one)>InpMaxLeverage*bal/per));}
}

void OnTick(){
   datetime now=TimeCurrent(); int nm=NyMin(now),today=NyKey(now),dw=NyDow(now); ulong t; int side=PosSide(t);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(side!=0&&(nm>=InpFlatMinNY||today!=g_posDay)&&now-g_lastClose>=60){g_lastClose=now; if(CloseAll()){nFlat++;side=0;}}
   if(side==0) g_shadow=0;
   if(dw<1||dw>5||nm>=InpFlatMinNY) return;
   if(InpStrategy==1) VwapTick(now,nm,today,side); else OrbTick(now,nm,today,side);
}
int OnInit(){ MathSrand(InpSeed); return INIT_SUCCEEDED; }
void OnDeinit(const int r){PrintFormat("PVO_SUMMARY entries=%I64d reversals=%I64d flat=%I64d small=%I64d doji=%I64d",nEnt,nRev,nFlat,nSmall,nDoji);}
