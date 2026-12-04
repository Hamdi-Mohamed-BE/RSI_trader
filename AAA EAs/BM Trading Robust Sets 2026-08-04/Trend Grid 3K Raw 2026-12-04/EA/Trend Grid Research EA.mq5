#property strict
#property version "1.00"
#property description "Tester-only trend-directed doubling grid (RULES.md 2026-12-04). Based on XAU Doubling Grid Raw 2026-09-13."
#include <Trade/Trade.mqh>
input int    InpDirMode=0;          // 0 trend EMA50/200 D1, 1 always long, 2 random
input int    InpSeed=1;
input double InpStepPct=0.5;        // grid step, % of first entry
input double InpStartNotional=4000; // USD notional of leg 1
input double InpMult=2.0;
input double InpDailyTarget=300.0;
input int    InpMaxLegs=0;          // 0 = no cap
input double InpBasketStopPct=0;    // 0 = none; else % of balance at basket start
input long   InpMagic=84913101;
input int    InpDeviationPoints=300;
CTrade trade;
int hF=INVALID_HANDLE,hS=INVALID_HANDLE;
int dir=0,legs=0,maxLegs=0,blocked=0,baskets=0,basketStops=0,buys=0,sells=0;
long dayKey=0;
double firstEntry=0,step=0,startLot=0,startBal=0,dayBal=0,basketBal=0,peak=0,maxDD=0,maxDDcash=0,minEq=1e100,maxLots=0;
datetime lastRetry=0,firstSO=0,firstFlat6k=0,firstTick=0;
bool stopReq=false;

long Day(datetime t){MqlDateTime d;TimeToStruct(t,d);return d.year*10000+d.mon*100+d.day;}
double Norm(double v){double s=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);return MathRound(v/s)*s;}
double OpenLots(int &n){n=0;double l=0;for(int i=PositionsTotal()-1;i>=0;i--)if(PositionGetTicket(i)>0&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic){n++;l+=PositionGetDouble(POSITION_VOLUME);}return l;}
double Floating(){double p=0;for(int i=PositionsTotal()-1;i>=0;i--)if(PositionGetTicket(i)>0&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic)p+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);return p;}
void Track()
{
 double e=AccountInfoDouble(ACCOUNT_EQUITY);peak=MathMax(peak,e);minEq=MathMin(minEq,e);
 maxDDcash=MathMax(maxDDcash,peak-e);if(peak>0)maxDD=MathMax(maxDD,100*(peak-e)/peak);
 int n;maxLots=MathMax(maxLots,OpenLots(n));maxLegs=MathMax(maxLegs,legs);
}
int TrendDir()
{
 if(InpDirMode==1)return 1;
 if(InpDirMode==2)return (MathRand()%2==0)?1:-1;
 double a[],b[];ArraySetAsSeries(a,true);ArraySetAsSeries(b,true);
 if(CopyBuffer(hF,0,1,1,a)<1||CopyBuffer(hS,0,1,1,b)<1)return 0;
 return a[0]>b[0]?1:-1;
}
double LegLots(int k){return Norm(MathMax(startLot*MathPow(InpMult,k),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)));}
bool OpenLeg()
{
 MqlTick q;if(!SymbolInfoTick(_Symbol,q)||q.ask<=0||q.bid<=0)return false;
 if(legs==0)
 {
  double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE),ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
  double perLot=q.ask*tv/ts;startLot=Norm(MathMax(InpStartNotional/perLot,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)));
 }
 double lots=LegLots(legs);
 if(lots>SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)+1e-9){blocked++;lastRetry=TimeCurrent();return false;}
 bool ok=dir>0?trade.Buy(lots,_Symbol,0,0,0,"TG|"+(string)baskets+"|"+(string)legs):trade.Sell(lots,_Symbol,0,0,0,"TG|"+(string)baskets+"|"+(string)legs);
 uint rc=trade.ResultRetcode();
 if(!ok||(rc!=TRADE_RETCODE_DONE&&rc!=TRADE_RETCODE_DONE_PARTIAL)){blocked++;lastRetry=TimeCurrent();Track();return false;}
 if(legs==0){firstEntry=trade.ResultPrice();step=firstEntry*InpStepPct/100.0;if(dir>0)buys++;else sells++;}
 legs++;lastRetry=0;Track();return true;
}
void CloseAll(string why)
{
 for(int guard=0;guard<200;guard++)
 {
  ulong oldest=0;
  for(int i=PositionsTotal()-1;i>=0;i--){ulong t=PositionGetTicket(i);if(t&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic&&(oldest==0||t<oldest))oldest=t;}
  if(oldest==0)break;
  if(!trade.PositionClose(oldest)){Track();return;}
  Track();
 }
 int n;OpenLots(n);if(n>0)return;
 if(why=="stop")basketStops++;
 legs=0;firstEntry=0;dir=0;
 if(firstFlat6k==0&&AccountInfoDouble(ACCOUNT_BALANCE)>=2*startBal)firstFlat6k=TimeCurrent();
}
void OnTick()
{
 if(firstTick==0)firstTick=TimeCurrent();
 long today=Day(TimeCurrent());if(today!=dayKey){dayKey=today;dayBal=AccountInfoDouble(ACCOUNT_BALANCE);}
 Track();if(stopReq)return;
 MqlTick q;if(!SymbolInfoTick(_Symbol,q)||q.bid<=0||q.ask<=0)return;
 int n;OpenLots(n);
 if(n==0)
 {
  if(legs>0){legs=0;firstEntry=0;dir=0;}
  if(AccountInfoDouble(ACCOUNT_BALANCE)-dayBal>=InpDailyTarget)return;
  if(lastRetry&&TimeCurrent()-lastRetry<60)return;
  int d=TrendDir();if(d==0)return;
  dir=d;baskets++;basketBal=AccountInfoDouble(ACCOUNT_BALANCE);OpenLeg();return;
 }
 if(legs==0)return;
 if(InpBasketStopPct>0&&Floating()<=-InpBasketStopPct/100.0*basketBal){CloseAll("stop");return;}
 double px=dir>0?q.bid:q.ask;
 double target=legs==1?firstEntry+dir*step:firstEntry;
 if(dir*(px-target)>=0){CloseAll("target");return;}
 if(InpMaxLegs>0&&legs>=InpMaxLegs)return;
 double add=firstEntry-dir*step*legs,apx=dir>0?q.ask:q.bid;
 if(dir*(add-apx)>=0&&(lastRetry==0||TimeCurrent()-lastRetry>=60))OpenLeg();
}
void OnTradeTransaction(const MqlTradeTransaction &t,const MqlTradeRequest &r,const MqlTradeResult &res)
{
 if(t.type!=TRADE_TRANSACTION_DEAL_ADD||t.deal==0||!HistoryDealSelect(t.deal))return;
 if(HistoryDealGetInteger(t.deal,DEAL_REASON)==DEAL_REASON_SO&&firstSO==0){firstSO=(datetime)HistoryDealGetInteger(t.deal,DEAL_TIME);stopReq=true;TesterStop();}
}
int OnInit()
{
 if(!MQLInfoInteger(MQL_TESTER))return INIT_FAILED;
 if(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING||InpStepPct<=0||InpMult<1)return INIT_PARAMETERS_INCORRECT;
 hF=iMA(_Symbol,PERIOD_D1,50,0,MODE_EMA,PRICE_CLOSE);hS=iMA(_Symbol,PERIOD_D1,200,0,MODE_EMA,PRICE_CLOSE);
 if(hF==INVALID_HANDLE||hS==INVALID_HANDLE)return INIT_FAILED;
 MathSrand(InpSeed);startBal=AccountInfoDouble(ACCOUNT_BALANCE);peak=startBal;
 trade.SetExpertMagicNumber(InpMagic);trade.SetDeviationInPoints(InpDeviationPoints);trade.SetTypeFillingBySymbol(_Symbol);
 return INIT_SUCCEEDED;
}
string S(datetime t){return t?TimeToString(t,TIME_DATE|TIME_SECONDS):"";}
void OnDeinit(const int why)
{
 Track();int n;double l=OpenLots(n);
 PrintFormat("GRIDSUM first_tick=%s|last_tick=%s|first_stopout=%s|first_flat_6k=%s|start_balance=%.2f|final_balance=%.2f|final_equity=%.2f|max_equity=%.2f|min_equity=%.2f|max_dd_pct=%.4f|max_dd_cash=%.2f|max_lots=%.4f|max_legs=%d|baskets=%d|buy_baskets=%d|sell_baskets=%d|basket_stops=%d|blocked=%d|open_legs=%d|open_lots=%.4f|start_lot=%.4f",
   S(firstTick),S(TimeCurrent()),S(firstSO),S(firstFlat6k),startBal,AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY),peak,minEq,maxDD,maxDDcash,maxLots,maxLegs,baskets,buys,sells,basketStops,blocked,n,l,startLot);
}
