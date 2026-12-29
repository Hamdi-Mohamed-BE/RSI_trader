// ---- Calyx Live profile order gate (2026-12-29). Runs only when InpLiveRisk=true (RiskSupport.mqh). For every NEW entry (market or pending):
//  1. today's closed loss (broker server day; Exness = UTC) >= InpLiveDailyStop % of the day-start balance -> refused (own pending entries deleted by LR_Tick)
//  2. risk to the stop loss > budget -> lots rounded DOWN to fit the budget; below the broker minimum -> minimum only if it risks <= InpLiveMinLotMultiple x budget
//  3. total open risk of ALL positions on the account (to their current stop; a position without a stop counts as InpLiveRiskMax %) + this entry
//     > InpLiveOpenRiskCap % of balance -> cut to the room left if that still risks >= InpLiveMinCut %, else refused
//  Pending orders are checked when placed; a later fill is not re-checked (disclosed). Entries without a stop loss pass unchanged.
datetime lr_last_say=0, lr_last_tick=0;
void LR_Say(const string text){ if(TimeCurrent()-lr_last_say<60)return; lr_last_say=TimeCurrent(); Print("Calyx Live: ",text); }

bool LR_DailyStopped()
{
 if(!InpLiveRisk || InpLiveDailyStop<=0)return false;
 datetime now=TimeCurrent(), day=now-(now%86400);
 if(!HistorySelect(day,now+86400))return false;
 double pnl=0.0, ops=0.0;
 for(int i=HistoryDealsTotal()-1;i>=0;i--)
 {
  ulong d=HistoryDealGetTicket(i); if(d==0)continue;
  double a=LR_DealAmount(d); if(LR_IsTradeDeal(HistoryDealGetInteger(d,DEAL_TYPE))) pnl+=a; else ops+=a;
 }
 double start=AccountInfoDouble(ACCOUNT_BALANCE)-pnl-ops;
 return start>0 && pnl<=-InpLiveDailyStop/100.0*start;
}

double LR_Loss(const string sym,const int dir,const double vol,const double price,const double sl)
{
 if(sl<=0||vol<=0||price<=0)return -1.0;
 double p=0.0; if(!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,vol,price,sl,p))return -1.0;
 return MathMax(0.0,-p);
}

double LR_OpenRisk()
{
 ulong keep=(ulong)PositionGetInteger(POSITION_TICKET); double total=0.0, bal=AccountInfoDouble(ACCOUNT_BALANCE);
 for(int i=PositionsTotal()-1;i>=0;i--)
 {
  ulong t=PositionGetTicket(i); if(t==0)continue;
  double sl=PositionGetDouble(POSITION_SL); int dir=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;
  double l=LR_Loss(PositionGetString(POSITION_SYMBOL),dir,PositionGetDouble(POSITION_VOLUME),PositionGetDouble(POSITION_PRICE_OPEN),sl);
  total+=l<0?bal*InpLiveRiskMax/100.0:l;
 }
 if(keep>0)PositionSelectByTicket(keep);
 return total;
}

double LR_Floor(const string sym,const double v)
{
 double st=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP); if(st<=0)st=0.01;
 return NormalizeDouble(MathFloor(v/st+1e-9)*st,8);
}

// true = send req (volume may be reduced); false = refused (result filled)
bool LR_Admit(MqlTradeRequest &req,MqlTradeResult &result)
{
 if(LR_DailyStopped()) return CNO_Reject(result,StringFormat("Calyx Live: daily stop %.2f%% reached; no new entries today",InpLiveDailyStop));
 int dir=CNO_Dir(req.type); string sym=req.symbol;
 double price=req.price;
 if(req.action==TRADE_ACTION_DEAL || price<=0){MqlTick k; if(!SymbolInfoTick(sym,k))return true; price=dir>0?k.ask:k.bid;}
 double per=LR_Loss(sym,dir,1.0,price,req.sl);
 if(per<=0){LR_Say("entry without a stop loss on "+sym+" passed unchanged"); return true;}
 double bal=AccountInfoDouble(ACCOUNT_BALANCE), budget=LR_Budget(), mn=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN), v=req.volume;
 if(v*per>budget*1.0000001)
 {
  double f=LR_Floor(sym,budget/per);
  if(f<mn-1e-9){ if(mn*per<=InpLiveMinLotMultiple*budget+1e-9 && v>=mn-1e-9) f=mn; else return CNO_Reject(result,StringFormat("Calyx Live: minimum lot on %s risks %.2f > %.1fx budget %.2f; entry skipped",sym,mn*per,InpLiveMinLotMultiple,budget)); }
  v=MathMin(v,f);
 }
 if(InpLiveOpenRiskCap>0)
 {
  double room=InpLiveOpenRiskCap/100.0*bal-LR_OpenRisk();
  if(v*per>room+1e-9)
  {
   if(room<InpLiveMinCut/100.0*bal) return CNO_Reject(result,StringFormat("Calyx Live: open risk cap %.1f%% full (room %.2f); entry refused",InpLiveOpenRiskCap,room));
   double f=LR_Floor(sym,room/per);
   if(f<mn-1e-9 || f*per<InpLiveMinCut/100.0*bal) return CNO_Reject(result,StringFormat("Calyx Live: open risk cap %.1f%%: room %.2f too small on %s; entry refused",InpLiveOpenRiskCap,room,sym));
   v=MathMin(v,f);
  }
 }
 if(v<req.volume-1e-9) PrintFormat("Calyx Live: %s %s volume %.2f -> %.2f (risk %.2f, budget %.2f)",sym,dir>0?"buy":"sell",req.volume,v,v*per,budget);
 req.volume=v; return true;
}

// daily stop: delete this EA's own pending entry orders (called from CNO_Tick, at most every 10 s)
void LR_Tick()
{
 if(!InpLiveRisk || InpLiveDailyStop<=0 || TimeCurrent()-lr_last_tick<10)return;
 lr_last_tick=TimeCurrent();
 if(OrdersTotal()==0 || !LR_DailyStopped())return;
 CNO_Load();
 for(int i=OrdersTotal()-1;i>=0;i--)
 {
  ulong t=OrderGetTicket(i); if(t==0 || !CNO_Mine((ulong)OrderGetInteger(ORDER_MAGIC)))continue;
  MqlTradeRequest r={}; MqlTradeResult res={}; r.action=TRADE_ACTION_REMOVE; r.order=t;
  if(::OrderSend(r,res)) PrintFormat("Calyx Live: daily stop - deleted own pending order #%I64u",t);
 }
}
// ---- end Calyx Live profile order gate
