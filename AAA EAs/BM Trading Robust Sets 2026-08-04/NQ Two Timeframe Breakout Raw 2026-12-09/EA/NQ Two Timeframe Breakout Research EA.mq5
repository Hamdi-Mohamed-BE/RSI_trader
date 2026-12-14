#property strict
#property version "1.00"
#property description "Research only (2026-12-09). Algovibes E9 two-timeframe breakout (RULES.md): H1 SMA100 +/- 1.5 ATR band, signal 0.5 M5 close + 0.5 H1 EMA3, fresh cross, stop-and-reverse at 1.5 ATR, trail on H1 SMA14 after +1 ATR."
#include <Trade/Trade.mqh>

input int    InpCentrePeriod=100;
input double InpBandAtr=1.5;
input int    InpAtrPeriod=14;
input int    InpFastEma=3;
input double InpMix=0.5;                  // weight of the M5 close in the signal price
input double InpStopAtr=1.5;              // flip distance
input bool   InpFlip=true;                // false = the stop is a plain exit
input double InpTrailStartAtr=1.0;
input int    InpTrailMa=14;
input bool   InpFreshCross=true;          // false = enter whenever the signal is beyond the band (STATE)
input double InpRiskPercent=1.0;
input bool   InpRandomDirection=false;    // control: same signals, random side
input int    InpSeed=1;
input int    InpDeviationPoints=200;
input long   InpMagic=26120901;

CTrade g_tr; int hC=INVALID_HANDLE,hA=INVALID_HANDLE,hE=INVALID_HANDLE,hT=INVALID_HANDLE;
datetime g_bar=0; int g_prevState=0; bool g_havePrev=false; int g_flipDir=0; double g_entry=0,g_entryA=0; bool g_trailOn=false; datetime g_lastTry=0;
long nSig=0,nEnt=0,nFlip=0,nTrail=0,nFail=0;

int PosSide(ulong &t){for(int i=PositionsTotal()-1;i>=0;i--){ulong k=PositionGetTicket(i);if(!k||PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;if(PositionGetInteger(POSITION_MAGIC)==InpMagic){t=k;return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;}}return 0;}
bool H1(int h,double &v){double b[1]; if(CopyBuffer(h,0,1,1,b)!=1||b[0]==EMPTY_VALUE||b[0]<=0) return false; v=b[0]; return true;}

double Lots(int dir,double e,double sl){
   double one=0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,e,sl,one)||MathAbs(one)<=0) return 0;
   double mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double raw=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0/MathAbs(one);
   return MathMax(mn,MathMin(mx,MathCeil((MathMin(raw,mx)-1e-12)/st)*st));
}

bool Open(int dir,string why){
   double a; if(!H1(hA,a)) return false;
   MqlTick k; if(!SymbolInfoTick(_Symbol,k)) return false; int dg=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double e=dir>0?k.ask:k.bid,sl=NormalizeDouble(e-dir*InpStopAtr*a,dg),v=Lots(dir,e,sl); if(v<=0) return false;
   bool ok=dir>0?g_tr.Buy(v,_Symbol,0,sl,0,why):g_tr.Sell(v,_Symbol,0,sl,0,why);
   if(ok&&g_tr.ResultRetcode()==TRADE_RETCODE_DONE){
      nEnt++; g_entry=g_tr.ResultPrice()>0?g_tr.ResultPrice():e; g_entryA=a; g_trailOn=false;
      PrintFormat("TTB_ENTRY %s %s e=%.2f sl=%.2f atr=%.2f lots=%.2f",why,dir>0?"buy":"sell",g_entry,sl,a,v); return true;}
   nFail++; return false;
}

void OnTradeTransaction(const MqlTradeTransaction &t,const MqlTradeRequest &rq,const MqlTradeResult &rs){
   if(t.type!=TRADE_TRANSACTION_DEAL_ADD||!HistoryDealSelect(t.deal)) return;
   if(HistoryDealGetInteger(t.deal,DEAL_MAGIC)!=InpMagic||HistoryDealGetString(t.deal,DEAL_SYMBOL)!=_Symbol) return;
   if(HistoryDealGetInteger(t.deal,DEAL_ENTRY)!=DEAL_ENTRY_OUT||HistoryDealGetInteger(t.deal,DEAL_REASON)!=DEAL_REASON_SL) return;
   if(!InpFlip) return;
   g_flipDir=HistoryDealGetInteger(t.deal,DEAL_TYPE)==DEAL_TYPE_SELL?-1:1;   // a long is closed by a SELL deal -> flip short
}

void OnTick(){
   g_tr.SetDeviationInPoints(InpDeviationPoints); g_tr.SetTypeFillingBySymbol(_Symbol); g_tr.SetExpertMagicNumber((ulong)InpMagic);
   ulong t=0; int side=PosSide(t);
   if(g_flipDir!=0&&side==0&&TimeCurrent()-g_lastTry>=1){g_lastTry=TimeCurrent(); if(Open(g_flipDir,"FLIP")){nFlip++;g_flipDir=0;} return;}
   if(side!=0) g_flipDir=0;
   datetime b=iTime(_Symbol,PERIOD_M5,0); if(b<=0||b==g_bar) return; g_bar=b;
   double c5=iClose(_Symbol,PERIOD_M5,1); if(c5<=0) return;
   double cen,a,fe,tm; if(!H1(hC,cen)||!H1(hA,a)||!H1(hE,fe)||!H1(hT,tm)) return;
   double sig=InpMix*c5+(1.0-InpMix)*fe,up=cen+InpBandAtr*a,lo=cen-InpBandAtr*a;
   int st=sig>up?1:(sig<lo?-1:0);
   int prev=g_prevState; bool hp=g_havePrev; g_prevState=st; g_havePrev=true;
   if(side!=0){
      if(!g_trailOn&&side*(c5-g_entry)>=InpTrailStartAtr*g_entryA) g_trailOn=true;
      if(g_trailOn&&side*(c5-tm)<0){ if(g_tr.PositionClose(t,InpDeviationPoints)){nTrail++;PrintFormat("TTB_TRAIL_EXIT c5=%.2f ma=%.2f",c5,tm);} }
      return;
   }
   if(g_flipDir!=0) return;
   if(st==0) return;
   if(InpFreshCross&&(!hp||prev==st)) return;
   nSig++; int dir=st;
   if(InpRandomDirection) dir=((MathRand()&1)==1)?1:-1;
   Open(dir,"TTB");
}
int OnInit(){
   hC=iMA(_Symbol,PERIOD_H1,InpCentrePeriod,0,MODE_SMA,PRICE_CLOSE); hA=iATR(_Symbol,PERIOD_H1,InpAtrPeriod);
   hE=iMA(_Symbol,PERIOD_H1,InpFastEma,0,MODE_EMA,PRICE_CLOSE); hT=iMA(_Symbol,PERIOD_H1,InpTrailMa,0,MODE_SMA,PRICE_CLOSE);
   if(hC==INVALID_HANDLE||hA==INVALID_HANDLE||hE==INVALID_HANDLE||hT==INVALID_HANDLE) return INIT_FAILED;
   MathSrand(InpSeed); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){PrintFormat("TTB_SUMMARY signals=%I64d entries=%I64d flips=%I64d trailexits=%I64d fails=%I64d",nSig,nEnt,nFlip,nTrail,nFail);}
