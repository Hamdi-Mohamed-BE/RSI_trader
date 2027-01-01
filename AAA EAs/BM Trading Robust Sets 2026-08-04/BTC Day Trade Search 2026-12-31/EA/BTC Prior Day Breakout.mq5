// Calyx 2026-12-31 BTC Day Trade Search idea C research EA: prior-day high / low breakout (ideas.py pdhl). Server clock = UTC (custom BTCUSD.ftm2).
// Mon-Fri: at 00:00 UTC buy stop at the previous UTC day's high, sell stop at its low (market order if already through); stop = previous-day midpoint;
// no target; first fill cancels the other order; unfilled orders deleted at InpLastEntryH; position closed at InpExitH. Risk = fixed USD to the stop.
#property strict
#include <Trade/Trade.mqh>
input int    InpSide=0;           // 0 both, 1 long only, -1 short only
input int    InpRangeHours=24;    // range = the last N hours before 00:00 UTC (24 = previous UTC day)
input int    InpLastEntryH=20;    // stop orders live 00:00 -> this UTC hour
input int    InpExitH=23;         // close at this UTC hour (24 = midnight)
input int    InpStopMode=0;       // 0 range midpoint, 1 opposite side of the range, 2 InpStopATR x daily ATR(14) from the fill
input double InpStopATR=0.5;
input double InpTargetR=0;        // 0 = no target
input double InpBreakEvenR=0;     // move stop to entry at +N R (0 = off)
input double InpTrailR=0;         // trail N R behind the best price once +InpTrailStartR (0 = off)
input double InpTrailStartR=1;
input double InpRiskUSD=500;
input long   InpMagic=26123103;
CTrade T; int g_day=-1; bool g_done=false; double g_hi=0, g_lo=0, g_mid=0, g_dist=0, g_best=0, g_open=0;
bool Mine(){ return PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol; }
ulong MyPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && Mine()) return tk; } return 0; }
void DelOrders(){ for(int i=OrdersTotal()-1;i>=0;i--){ ulong tk=OrderGetTicket(i); if(OrderSelect(tk) && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) T.OrderDelete(tk); } }
int OrderCount(){ int n=0; for(int i=OrdersTotal()-1;i>=0;i--){ ulong tk=OrderGetTicket(i); if(OrderSelect(tk) && OrderGetInteger(ORDER_MAGIC)==InpMagic && OrderGetString(ORDER_SYMBOL)==_Symbol) n++; } return n; }
double Lots(double dist){ double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE), st=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(dist<=0||tv<=0||ts<=0) return 0; double v=InpRiskUSD/(dist/ts*tv); v=MathFloor(v/st+1e-9)*st; return MathMax(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),MathMin(v,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX))); }
double DailyATR(datetime d0){ MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,d0-20*86400,d0-1,r); if(n<=0) return 0; double rg[]; int k=0, cur=-1; double hi=0, lo=0;
   for(int i=0;i<n;i++){ int d=(int)(r[i].time/86400); if(d!=cur){ if(cur>=0){ ArrayResize(rg,k+1); rg[k++]=hi-lo; } cur=d; hi=r[i].high; lo=r[i].low; } else { hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); } }
   if(cur>=0){ ArrayResize(rg,k+1); rg[k++]=hi-lo; } if(k<14) return 0; double s=0; for(int i=k-14;i<k;i++) s+=rg[i]; return s/14; }
double StopFor(int side,double fill){ if(InpStopMode==0) return g_mid; if(InpStopMode==1) return side>0?g_lo:g_hi; return side>0?fill-g_dist:fill+g_dist; }
void Place(int side,double level){
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double px = side>0 ? MathMax(level,ask) : MathMin(level,bid); double sl=NormalizeDouble(StopFor(side,px),_Digits); double dist=MathAbs(px-sl);
   if((side>0 && sl>=px) || (side<0 && sl<=px)) return; double v=Lots(dist); double tp=InpTargetR>0?NormalizeDouble(px+side*InpTargetR*dist,_Digits):0;
   if(side>0){ if(ask>=level) T.Buy(v,_Symbol,ask,sl,tp,"PDHL buy"); else T.BuyStop(v,NormalizeDouble(level,_Digits),_Symbol,sl,tp,ORDER_TIME_GTC,0,"PDHL buy"); }
   else      { if(bid<=level) T.Sell(v,_Symbol,bid,sl,tp,"PDHL sell"); else T.SellStop(v,NormalizeDouble(level,_Digits),_Symbol,sl,tp,ORDER_TIME_GTC,0,"PDHL sell"); }
}
void Manage(ulong tk){
   if(InpBreakEvenR<=0 && InpTrailR<=0) return; if(!PositionSelectByTicket(tk)) return;
   bool lg=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY; double px=lg?SymbolInfoDouble(_Symbol,SYMBOL_BID):SymbolInfoDouble(_Symbol,SYMBOL_ASK), sl=PositionGetDouble(POSITION_SL), tp=PositionGetDouble(POSITION_TP);
   if(g_open<=0){ g_open=PositionGetDouble(POSITION_PRICE_OPEN); g_dist=MathAbs(g_open-sl); g_best=px; } if(g_dist<=0) return;
   g_best=lg?MathMax(g_best,px):MathMin(g_best,px); double prof=(lg?g_best-g_open:g_open-g_best)/g_dist; double ns=sl;
   if(InpBreakEvenR>0 && prof>=InpBreakEvenR) ns=lg?MathMax(ns,g_open):MathMin(ns,g_open);
   if(InpTrailR>0 && prof>=InpTrailStartR){ double t=lg?g_best-InpTrailR*g_dist:g_best+InpTrailR*g_dist; ns=lg?MathMax(ns,t):MathMin(ns,t); }
   ns=NormalizeDouble(ns,_Digits); if((lg && ns>sl+_Point) || (!lg && ns<sl-_Point)) T.PositionModify(tk,ns,tp);
}
int OnInit(){ T.SetExpertMagicNumber(InpMagic); return INIT_SUCCEEDED; }
void OnTick(){
   datetime now=TimeCurrent(); MqlDateTime s; TimeToStruct(now,s); int day=(int)(now/86400); int h=s.hour; ulong pos=MyPos();
   if(pos){ if(OrderCount()>0) DelOrders(); Manage(pos); if(h>=InpExitH){ T.PositionClose(pos); } return; }
   if(day!=g_day){ g_day=day; g_done=false; g_open=0; DelOrders();
      if(s.day_of_week==0 || s.day_of_week==6 || h>=InpLastEntryH) { g_done=true; return; }
      datetime d0=(datetime)(day*86400); MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,d0-InpRangeHours*3600,d0-1,r); if(n<=0){ g_done=true; return; }
      g_hi=r[0].high; g_lo=r[0].low; for(int i=1;i<n;i++){ g_hi=MathMax(g_hi,r[i].high); g_lo=MathMin(g_lo,r[i].low); } g_mid=(g_hi+g_lo)/2;
      if(InpStopMode==2){ g_dist=InpStopATR*DailyATR(d0); if(g_dist<=0){ g_done=true; return; } }
      if(InpSide>=0) Place(1,g_hi); if(InpSide<=0 && MyPos()==0) Place(-1,g_lo);
      g_done=true; return; }
   if(h>=InpLastEntryH && OrderCount()>0) DelOrders();
}
void OnTradeTransaction(const MqlTradeTransaction &t,const MqlTradeRequest &q,const MqlTradeResult &r){ if(t.type==TRADE_TRANSACTION_DEAL_ADD && MyPos()) { g_open=0; DelOrders(); } }
