#property strict
#property version "1.00"
#property description "Research only (2026-12-24). QuantLab Noise Band video version: band = k*sqrt(K)*mean range of the last 28 candles around the 09:00 price. RULES.md."
#include <Trade/Trade.mqh>

input int    InpClock=0;                 // 0 New York, 1 Frankfurt
input int    InpRefMin=540;              // reference time (local minutes), 540 = 09:00
input int    InpFirstCheckMin=600;       // first candle-close time checked (local minutes)
input int    InpLastCheckMin=780;        // last candle-close time checked
input int    InpFlatMin=955;             // flat time (local minutes)
input double InpK=1.4;
input int    InpRangeBars=28;
input double InpStopMult=1.0;            // stop = this x band offset
input double InpTargetR=2.0;             // 0 = no target
input bool   InpTrail=false;             // trail at the initial stop distance behind the best price
input double InpTrailStartR=1.0;
input double InpRiskPercent=1.0;
input bool   InpRandomDirection=false;
input int    InpSeed=1;
input int    InpServerUtcOffsetHours=0;
input int    InpDeviationPoints=50;
input long   InpMagic=2612240;

CTrade g_trade; datetime g_last_bar=0; int g_day=0; bool g_traded=false; double g_risk=0.0,g_best=0.0; long g_signals=0,g_entries=0,g_flat=0;

datetime NthSunday(int y,int m,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((7-d.day_of_week)%7)+7*(n-1))*86400);}
datetime LastSunday(int y,int m){MqlDateTime t={};t.year=y;t.mon=m+1;t.day=1;if(m==12){t.year=y+1;t.mon=1;}datetime x=StructToTime(t)-86400;MqlDateTime d;TimeToStruct(x,d);return x-(datetime)(d.day_of_week*86400);}
bool NyDst(datetime u){MqlDateTime d;TimeToStruct(u,d);return u>=NthSunday(d.year,3,2)+7*3600&&u<NthSunday(d.year,11,1)+6*3600;}
bool EuDst(datetime u){MqlDateTime d;TimeToStruct(u,d);return u>=LastSunday(d.year,3)+3600&&u<LastSunday(d.year,10)+3600;}
int SrvOff(){if((bool)MQLInfoInteger(MQL_TESTER))return InpServerUtcOffsetHours*3600;datetime s=TimeTradeServer(),u=TimeGMT();if(s<=0||u<=0)return InpServerUtcOffsetHours*3600;return (int)MathRound((double)(s-u)/1800.0)*1800;}
datetime Loc(datetime server){datetime u=server-SrvOff();if(InpClock==1)return u+(EuDst(u)?2:1)*3600;return u-(NyDst(u)?4:5)*3600;}
int LMin(datetime s){MqlDateTime n;TimeToStruct(Loc(s),n);return n.hour*60+n.min;}
int LKey(datetime s){MqlDateTime n;TimeToStruct(Loc(s),n);return n.year*10000+n.mon*100+n.day;}
int LDow(datetime s){MqlDateTime n;TimeToStruct(Loc(s),n);return n.day_of_week;}

bool HasPos(ulong &ticket){for(int i=PositionsTotal()-1;i>=0;i--){ulong t=PositionGetTicket(i);if(t&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic){ticket=t;return true;}}return false;}
double Lots(ENUM_ORDER_TYPE type,double entry,double stop){
   double one=0.0; if(!OrderCalcProfit(type,_Symbol,1.0,entry,stop,one)||MathAbs(one)<=0.0) return 0.0;
   double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}
void Manage(){
   if(!InpTrail) return; ulong t; if(!HasPos(t)||g_risk<=0.0) return; MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return;
   int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1); double op=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP);
   double px=(dir>0?k.bid:k.ask); g_best=(dir>0?MathMax(g_best,px):MathMin(g_best,px)); if((g_best-op)*dir<InpTrailStartR*g_risk) return;
   int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS); double want=NormalizeDouble(g_best-dir*g_risk,dg);
   if((dir>0&&want>sl+_Point*0.5&&want<k.bid)||(dir<0&&want<sl-_Point*0.5&&want>k.ask)) g_trade.PositionModify(t,want,tp);
}
void OnBar(){
   ENUM_TIMEFRAMES tf=_Period; int tfm=PeriodSeconds(tf)/60; datetime t1=iTime(_Symbol,tf,1); if(t1<=0) return;
   int dow=LDow(t1); if(dow<1||dow>5) return; int key=LKey(t1); if(key!=g_day){g_day=key;g_traded=false;}
   int cm=LMin(t1)+tfm; if(cm<InpFirstCheckMin||cm>InpLastCheckMin||g_traded) return; ulong tk; if(HasPos(tk)) return;
   int sref=-1; for(int i=1;i<=60;i++){datetime bt=iTime(_Symbol,tf,i);if(bt<=0||LKey(bt)!=key)break;if(LMin(bt)==InpRefMin){sref=i;break;}}
   if(sref<0) return;
   double ref=iOpen(_Symbol,tf,sref),c=iClose(_Symbol,tf,1),sum=0; for(int i=1;i<=InpRangeBars;i++){double h=iHigh(_Symbol,tf,i),l=iLow(_Symbol,tf,i);if(h<=0)return;sum+=h-l;}
   double avg=sum/InpRangeBars; int K=(cm-InpRefMin)/tfm; if(K<1) return; double off=InpK*MathSqrt((double)K)*avg; int dir=0;
   if(c>ref+off) dir=1; else if(c<ref-off) dir=-1; if(dir==0) return;
   g_signals++; g_traded=true; if(InpRandomDirection) dir=((MathRand()&1)==1?1:-1);
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=(dir>0?k.ask:k.bid),dist=InpStopMult*off,stop=NormalizeDouble(e-dir*dist,dg),tp=(InpTargetR>0?NormalizeDouble(e+dir*InpTargetR*dist,dg):0.0);
   double v=Lots(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,e,stop); if(v<=0.0) return;
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(InpDeviationPoints); g_trade.SetTypeFillingBySymbol(_Symbol);
   bool ok=(dir>0?g_trade.Buy(v,_Symbol,0.0,stop,tp,"NB2"):g_trade.Sell(v,_Symbol,0.0,stop,tp,"NB2"));
   if(ok){g_entries++;g_risk=dist;g_best=e;PrintFormat("NB2_ENTRY %s K=%d ref=%.2f close=%.2f off=%.2f avg=%.2f lots=%.2f",dir>0?"buy":"sell",K,ref,c,off,avg,v);}
}
int OnInit(){if(InpK<=0||InpRangeBars<2||InpStopMult<=0||InpRiskPercent<=0)return INIT_PARAMETERS_INCORRECT;MathSrand(InpSeed);g_last_bar=iTime(_Symbol,_Period,0);
   PrintFormat("NB2_SPEC clock=%d ref=%d checks=%d-%d flat=%d k=%.2f tp=%.1f trail=%d",InpClock,InpRefMin,InpFirstCheckMin,InpLastCheckMin,InpFlatMin,InpK,InpTargetR,InpTrail);return INIT_SUCCEEDED;}
void OnDeinit(const int r){PrintFormat("NB2_SUMMARY signals=%I64d entries=%I64d flat_closes=%I64d",g_signals,g_entries,g_flat);}
void OnTick(){
   datetime now=TimeCurrent(); ulong t;
   if(HasPos(t)&&LMin(now)>=InpFlatMin&&LDow(now)>=1&&LDow(now)<=5){if(g_trade.PositionClose(t,InpDeviationPoints))g_flat++;}
   Manage(); datetime b0=iTime(_Symbol,_Period,0); if(b0>0&&b0!=g_last_bar){g_last_bar=b0;OnBar();}
}
