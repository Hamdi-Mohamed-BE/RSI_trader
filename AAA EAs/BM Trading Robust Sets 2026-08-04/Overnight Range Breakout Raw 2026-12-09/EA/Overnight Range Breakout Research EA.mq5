#property strict
#property version "1.00"
#property description "Research only (2026-12-09). Matteo Conti overnight range breakout: 16-17 NY range, candle close beyond it 18-19 NY, stop other side, 1:1, out 03:00 NY. RULES.md."
#include <Trade/Trade.mqh>

input int    InpSignalTf=5;              // signal candle minutes (5 or 1)
input int    InpSide=0;                  // 0 both, 1 long only, -1 short only
input double InpRiskPercent=1.0;
input double InpTargetR=1.0;
input int    InpMinRangeBars=30;
input int    InpExitMinNY=180;           // 03:00 NY
input bool   InpRandomDirection=false;
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;
input int    InpDeviationPoints=200;
input long   InpMagic=26120901;

CTrade g_tr; datetime g_bar=0,g_lastClose=0; int g_key=0,g_done=0,g_n=0; double g_hi=0,g_lo=0;
long nEnt=0,nNoRange=0,nTime=0,nSkip=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
bool UsDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);return utc>=NthSunday(d.year,3,2)+7*3600&&utc<NthSunday(d.year,11,1)+6*3600;}
datetime Ny(datetime server){datetime u=server-InpServerUtcOffsetHours*3600;return u-(UsDst(u)?4:5)*3600;}
int NyMin(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.hour*60+d.min;}
int NyDow(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.day_of_week;}
int NyKey(datetime s){MqlDateTime d;TimeToStruct(Ny(s),d);return d.year*10000+d.mon*100+d.day;}
int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}

void Enter(int dir,int key){
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=dir>0?k.ask:k.bid, sl=dir>0?g_lo:g_hi;
   if((dir>0&&sl>=k.bid)||(dir<0&&sl<=k.ask)){nSkip++;PrintFormat("ORNB_SKIP %d stop passed",key);return;}
   double R=MathAbs(e-sl); int side=dir;
   if(InpRandomDirection){ side=((MathRand()&1)==1)?1:-1; e=side>0?k.ask:k.bid; sl=e-side*R; }
   double tp=NormalizeDouble(e+side*InpTargetR*R,dg); sl=NormalizeDouble(sl,dg);
   double one=0; if(!OrderCalcProfit(side>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return;
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double v=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one); v=MathCeil(v/st-1e-9)*st; v=MathMax(mn,MathMin(mx,v));
   if(side>0?g_tr.Buy(v,_Symbol,0,sl,tp,"ORNB"):g_tr.Sell(v,_Symbol,0,sl,tp,"ORNB")){nEnt++;PrintFormat("ORNB_ENTRY %s e=%.2f sl=%.2f tp=%.2f lots=%.2f hi=%.2f lo=%.2f n=%d",side>0?"buy":"sell",e,sl,tp,v,g_hi,g_lo,g_n);}
}

void OnTick(){
   datetime now=TimeCurrent(); int nm=NyMin(now); ulong t; int side=PosSide(t);
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   if(side!=0&&nm>=InpExitMinNY&&nm<960&&now-g_lastClose>=60){g_lastClose=now; if(g_tr.PositionClose(t,InpDeviationPoints)) nTime++;}
   datetime b=iTime(_Symbol,PERIOD_M1,0); if(b<=0||b==g_bar) return; g_bar=b;
   MqlRates r[]; if(CopyRates(_Symbol,PERIOD_M1,1,1,r)!=1) return;
   int m=NyMin(r[0].time),dw=NyDow(r[0].time),key=NyKey(r[0].time);
   if(dw<1||dw>4) return;                                         // Monday-Thursday evenings
   if(m>=960&&m<1020){ if(g_key!=key){g_key=key;g_hi=r[0].high;g_lo=r[0].low;g_n=0;} g_hi=MathMax(g_hi,r[0].high); g_lo=MathMin(g_lo,r[0].low); g_n++; return; }
   int e=m+1; if(e<=1080||e>1140) return;                         // candle end 18:01 .. 19:00
   if(g_key!=key||g_done==key) return;
   if(g_n<InpMinRangeBars||g_hi<=g_lo){ g_done=key; nNoRange++; return; }
   if((e-1080)%InpSignalTf!=0) return;
   double c=r[0].close; int dir=c>g_hi?1:(c<g_lo?-1:0); if(dir==0) return;
   g_done=key; if(side!=0) return;
   if(InpSide!=0&&dir!=InpSide) return;
   Enter(dir,key);
}
int OnInit(){ MathSrand(InpSeed); return INIT_SUCCEEDED; }
void OnDeinit(const int r){PrintFormat("ORNB_SUMMARY entries=%I64d norange=%I64d timeexit=%I64d skip=%I64d",nEnt,nNoRange,nTime,nSkip);}
