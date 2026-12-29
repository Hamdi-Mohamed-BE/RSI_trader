//+------------------------------------------------------------------+
//| Calyx No Opposite (2026-11-17)                                   |
//| Owner: "build the no opposite trade rule into the EAs".          |
//| FundingPips support (2026-11-17): a buy and a sell on the same    |
//| symbol at the same time is forbidden hedging, no exceptions,     |
//| even from two independent strategies.                            |
//|                                                                  |
//| InpCalyxNoOpposite=false (default): every order goes exactly the |
//| old way (::OrderSend / ::OrderSendAsync), so results are the     |
//| tested ones.                                                     |
//| InpCalyxNoOpposite=true:                                         |
//|  1. a NEW market entry or pending order is refused while ANY     |
//|     position (any EA, any magic, manual too) is open on the same |
//|     symbol in the opposite direction. Same-direction stacking,   |
//|     closes, partial closes, SL/TP changes and deletions pass.    |
//|  2. the check and the send run under one account-wide lock file  |
//|     (Common\Files), so two EAs cannot open opposite sides at the |
//|     same moment.                                                 |
//|  3. CNO_Tick (wrapper OnTick, at most once per second): deletes  |
//|     this EA's own pending orders that face an opposite open      |
//|     position, and closes this EA's own position if it became the |
//|     newer side of an opposite pair (a pending fill in the same   |
//|     second as another EA's entry). Other EAs' orders and         |
//|     positions are never touched.                                 |
//| Guarded builds: the check runs inside the guard's own lock; the  |
//| guards refuse pending orders, so only rule 1 applies there.      |
//|                                                                  |
//| 2026-11-18 (v2): InpCalyxNewsBlock=true refuses NEW entries on a |
//| symbol while the Calyx News Guard helper chart has it blocked    |
//| (terminal global variable CNB_<symbol> = block end, server time).|
//| FTMO funded Standard / The5ers / FundingPips news windows. The   |
//| helper closes EA positions and deletes EA pending orders BEFORE  |
//| the window; this only stops new entries inside it. Default false.|
//+------------------------------------------------------------------+
#ifndef CALYX_NO_OPPOSITE_MQH
#define CALYX_NO_OPPOSITE_MQH

input bool InpCalyxNoOpposite=false; // Calyx: never hold a buy and a sell on the same symbol (FundingPips hedging rule); installer sets it
input bool InpCalyxNewsBlock=false;  // Calyx: no new entries while the Calyx News Guard blocks this symbol (news window); installer sets it

ulong    cno_magics[];
datetime cno_last_tick=0;
datetime cno_last_print=0;
bool     cno_loaded=false;

int CNO_Dir(const long type)
  {
   if(type==ORDER_TYPE_BUY || type==ORDER_TYPE_BUY_LIMIT || type==ORDER_TYPE_BUY_STOP || type==ORDER_TYPE_BUY_STOP_LIMIT)
      return 1;
   if(type==ORDER_TYPE_SELL || type==ORDER_TYPE_SELL_LIMIT || type==ORDER_TYPE_SELL_STOP || type==ORDER_TYPE_SELL_STOP_LIMIT)
      return -1;
   return 0;
  }

uint CNO_Hash(const string s)
  {
   uint h=2166136261;
   for(int i=0;i<StringLen(s);i++)
      h=(h^(uint)StringGetCharacter(s,i))*16777619;
   return h;
  }

string CNO_Key(const ulong magic)
  {
   return StringFormat("CNO_%u_%I64u",CNO_Hash(MQLInfoString(MQL_PROGRAM_NAME)+"|"+_Symbol),magic);
  }

void CNO_Load()
  {
   if(cno_loaded) return;
   cno_loaded=true;
   string prefix=StringFormat("CNO_%u_",CNO_Hash(MQLInfoString(MQL_PROGRAM_NAME)+"|"+_Symbol));
   for(int i=GlobalVariablesTotal()-1;i>=0;i--)
     {
      string name=GlobalVariableName(i);
      if(StringFind(name,prefix)!=0) continue;
      ulong magic=(ulong)StringToInteger(StringSubstr(name,StringLen(prefix)));
      bool known=false;
      for(int k=0;k<ArraySize(cno_magics);k++) if(cno_magics[k]==magic) known=true;
      if(!known){int n=ArraySize(cno_magics);ArrayResize(cno_magics,n+1);cno_magics[n]=magic;}
     }
  }

void CNO_Remember(const ulong magic)
  {
   if(magic==0) return;
   CNO_Load();
   for(int k=0;k<ArraySize(cno_magics);k++) if(cno_magics[k]==magic) return;
   int n=ArraySize(cno_magics);ArrayResize(cno_magics,n+1);cno_magics[n]=magic;
   if(!MQLInfoInteger(MQL_TESTER)) GlobalVariableSet(CNO_Key(magic),(double)TimeCurrent());
  }

bool CNO_Mine(const ulong magic)
  {
   CNO_Load();
   for(int k=0;k<ArraySize(cno_magics);k++) if(cno_magics[k]==magic) return true;
   return false;
  }

// true when any open position on symbol faces direction dir. Restores the caller's selected position.
bool CNO_OppositeOpen(const string symbol,const int dir)
  {
   if(dir==0) return false;
   ulong keep=(ulong)PositionGetInteger(POSITION_TICKET);
   bool found=false;
   for(int i=PositionsTotal()-1;i>=0 && !found;i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=symbol) continue;
      long type=PositionGetInteger(POSITION_TYPE);
      if((dir>0 && type==POSITION_TYPE_SELL) || (dir<0 && type==POSITION_TYPE_BUY)) found=true;
     }
   if(keep>0) PositionSelectByTicket(keep);
   return found;
  }

void CNO_Say(const string text)
  {
   if(TimeCurrent()-cno_last_print<60) return;
   cno_last_print=TimeCurrent();
   Print("Calyx no-opposite: ",text);
  }

bool CNO_Reject(MqlTradeResult &result,const string why)
  {
   ZeroMemory(result);
   result.retcode=TRADE_RETCODE_REJECT;
   result.comment="Calyx no-opposite: "+why;
   CNO_Say(why);
   return false;
  }

int CNO_Lock()
  {
   string name="CalyxNoOpposite-"+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+".lock";
   for(int k=0;k<40;k++)
     {
      int h=FileOpen(name,FILE_READ|FILE_WRITE|FILE_BIN|FILE_COMMON);
      if(h!=INVALID_HANDLE) return h;
      Sleep(25);
     }
   return INVALID_HANDLE;
  }

// v2: news window set by the Calyx News Guard helper chart (global variable CNB_<symbol> = end of the block, server time)
bool CNO_NewsBlocked(const string symbol)
  {
   string key="CNB_"+symbol;
   return GlobalVariableCheck(key) && (datetime)GlobalVariableGet(key)>TimeCurrent();
  }

bool CNO_IsEntry(const MqlTradeRequest &request)
  {
   return (request.action==TRADE_ACTION_DEAL && request.position==0) || request.action==TRADE_ACTION_PENDING;
  }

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

// Replacement for OrderSend / OrderSendAsync in the no-guard wrappers.
// Calyx Live 2026-12-29: with InpLiveRisk=false and InpCalyxNoOpposite=false every order goes the old way (::OrderSend), unchanged.
bool CalyxNoOppOrderSend(const MqlTradeRequest &request_in,MqlTradeResult &result,const bool async=false)
  {
   MqlTradeRequest request=request_in; CalyxApplyComment(request);   // CalyxComment 2026-12-20
   if(InpCalyxNewsBlock && CNO_IsEntry(request) && CNO_NewsBlocked(request.symbol))
      return CNO_Reject(result,"news window on "+request.symbol+"; entry refused");
   if((!InpCalyxNoOpposite && !InpLiveRisk) || !CNO_IsEntry(request))
     {
      bool sent=async ? ::OrderSendAsync(request,result) : ::OrderSend(request,result);
      if(sent && (InpCalyxNoOpposite || InpLiveRisk)) CNO_Remember(request.magic);
      return sent;
     }
   int lock=CNO_Lock();
   if(lock==INVALID_HANDLE) return CNO_Reject(result,"account lock busy; entry skipped");
   if(InpCalyxNoOpposite && CNO_OppositeOpen(request.symbol,CNO_Dir(request.type)))
     {
      FileClose(lock);
      return CNO_Reject(result,"opposite position open on "+request.symbol+"; entry refused");
     }
   if(InpLiveRisk && !LR_Admit(request,result)) { FileClose(lock); return false; }
   bool ok=async ? ::OrderSendAsync(request,result) : ::OrderSend(request,result);
   if(ok) CNO_Remember(request.magic);
   FileClose(lock);
   return ok;
  }

// Wrapper OnTick (no-guard builds). Only this EA's own orders / positions (magics it has sent) are touched.
void CNO_Tick()
  {
   LR_Tick();   // Calyx Live 2026-12-29 (no-op unless InpLiveRisk)
   if(!InpCalyxNoOpposite || TimeCurrent()==cno_last_tick) return;
   cno_last_tick=TimeCurrent();
   CNO_Load();
   if(ArraySize(cno_magics)==0) return;
   for(int i=OrdersTotal()-1;i>=0;i--)
     {
      ulong ticket=OrderGetTicket(i);
      if(ticket==0 || !CNO_Mine((ulong)OrderGetInteger(ORDER_MAGIC))) continue;
      string symbol=OrderGetString(ORDER_SYMBOL);
      if(!CNO_OppositeOpen(symbol,CNO_Dir(OrderGetInteger(ORDER_TYPE)))) continue;
      MqlTradeRequest r={};MqlTradeResult res={};
      r.action=TRADE_ACTION_REMOVE;r.order=ticket;
      if(::OrderSend(r,res)) PrintFormat("Calyx no-opposite: deleted own pending order #%I64u on %s (opposite position open)",ticket,symbol);
     }
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !CNO_Mine((ulong)PositionGetInteger(POSITION_MAGIC))) continue;
      string symbol=PositionGetString(POSITION_SYMBOL);
      long type=PositionGetInteger(POSITION_TYPE);
      long opened=PositionGetInteger(POSITION_TIME_MSC);
      double volume=PositionGetDouble(POSITION_VOLUME);
      bool older=false;
      for(int j=PositionsTotal()-1;j>=0 && !older;j--)
        {
         ulong other=PositionGetTicket(j);
         if(other==0 || other==ticket || PositionGetString(POSITION_SYMBOL)!=symbol || PositionGetInteger(POSITION_TYPE)==type) continue;
         if(PositionGetInteger(POSITION_TIME_MSC)<opened || (PositionGetInteger(POSITION_TIME_MSC)==opened && other<ticket)) older=true;
        }
      if(!older) continue;
      MqlTradeRequest r={};MqlTradeResult res={};
      r.action=TRADE_ACTION_DEAL;r.position=ticket;r.symbol=symbol;r.volume=volume;r.deviation=50;
      r.magic=0;
      r.type=type==POSITION_TYPE_BUY ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
      r.price=type==POSITION_TYPE_BUY ? SymbolInfoDouble(symbol,SYMBOL_BID) : SymbolInfoDouble(symbol,SYMBOL_ASK);
      long fill=SymbolInfoInteger(symbol,SYMBOL_FILLING_MODE);
      r.type_filling=(fill&SYMBOL_FILLING_FOK)!=0 ? ORDER_FILLING_FOK : ((fill&SYMBOL_FILLING_IOC)!=0 ? ORDER_FILLING_IOC : ORDER_FILLING_RETURN);
      if(::OrderSend(r,res)) PrintFormat("Calyx no-opposite: closed own position #%I64u on %s - it became the newer side of an opposite pair",ticket,symbol);
      else PrintFormat("Calyx no-opposite: could not close own opposite position #%I64u (%u) - close it manually",ticket,res.retcode);
     }
  }

#endif
