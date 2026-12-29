// Calyx 2026-12-28 EMA 12 / 100 cross, always in the market (stop and reverse), raw research EA (RULES.md).
#property strict
#include <Trade/Trade.mqh>
input int    InpFast=12;
input int    InpSlow=100;
input double InpNotional=100000;
input long   InpMagic=26122803;
CTrade T; int hF=INVALID_HANDLE, hS=INVALID_HANDLE; datetime g_bar=0;
int OnInit(){ T.SetExpertMagicNumber(InpMagic); hF=iMA(_Symbol,_Period,InpFast,0,MODE_EMA,PRICE_CLOSE); hS=iMA(_Symbol,_Period,InpSlow,0,MODE_EMA,PRICE_CLOSE); return (hF==INVALID_HANDLE||hS==INVALID_HANDLE)?INIT_FAILED:INIT_SUCCEEDED; }
int Pos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) return PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1; } return 0; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) T.PositionClose(tk); } }
double Lots(double px){ double cs=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), mx=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double l=MathFloor(InpNotional/(px*cs)/st+1e-9)*st; return MathMin(mx,MathMax(mn,NormalizeDouble(l,2))); }
void OnTick(){
   datetime b=iTime(_Symbol,_Period,0); if(b==g_bar) return; g_bar=b;
   double f[2], s[2]; if(CopyBuffer(hF,0,1,2,f)!=2 || CopyBuffer(hS,0,1,2,s)!=2) return;   // f[0] = bar 2, f[1] = bar 1
   int sig=0; if(f[1]>s[1] && f[0]<=s[0]) sig=1; if(f[1]<s[1] && f[0]>=s[0]) sig=-1; if(sig==0) return;
   int p=Pos(); if(p==sig) return; if(p!=0) CloseAll();
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(sig>0) T.Buy(Lots(ask),_Symbol,ask,0,0,"EMA cross buy"); else T.Sell(Lots(bid),_Symbol,bid,0,0,"EMA cross sell");
}
