"""2026-12-30 owner: "if trade is pending order don't count it till it's open; once a trade signal comes it takes full priority over the pending order: open the new trade and
update the pending order risk to fit in the room left and shrink if needed". Evidence / sim: Current vs Steady 2026-12-30/pn.py -> PN.json.
Guard input FTMOPendingNoRisk=false (old behaviour). true =
  1. pending orders (any, with or without SL) are NOT counted in the total open-risk cap, the symbol cap or the daily reserve until they fill;
  2. after every market entry the guard re-sizes the profile's breakout stop orders (magics FTMOOcoPairMagic / FTMOOcoPairMagic2 = Gold / BTC Gold Breakout) so that each one fits
     the room left (total cap, that symbol's cap, daily reserve [, floor buffer]); an order larger than the room is deleted and placed again with the smaller volume (same price, SL,
     TP, magic, comment); never below the broker minimum lot (the breakout orders stay "always placed", agreed 2026-12-09);
  3. a breakout stop order is placed at min(selected risk, room left), minimum lot floor.
A fill is still not checked (as before). Manual pending orders are never touched."""


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


FUNCS = r"""double FTMOSymCapFor(const string sym){if(FTMOSymbolRiskMultiple<=0)return DBL_MAX;if(sym==FTMOExpectedSymbol)return FTMOSymbolRiskCap();return FTMORiskBase()*FTMORiskCapPercent*(FTMOSymbolRiskMultiple/100.0);}
bool FTMORoomFor(const string sym,double &room) {   // 2026-12-30 pending rule: room left for one more entry on sym (pending orders not counted)
   int offset=0,e1=0,l1=0,d1=0;datetime utc=0;double anchor=0;
   if(!FTMOClock(offset,utc) || !FTMOLedger(anchor,e1,l1,d1,offset,utc))return false;
   double total=0,same=0,reserve=0;if(!FTMOExposure(sym,total,same,reserve))return false;
   double b0=MathMin(AccountInfoDouble(ACCOUNT_EQUITY),AccountInfoDouble(ACCOUNT_BALANCE)-reserve);
   room=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymCapFor(sym)-same,FTMODailyReserve()-(anchor-b0)));
   if(FTMO1FloorStop)room=MathMin(room,b0-FTMOEquityBuffer());
   return true;
}
bool FTMOPendingManaged(const long magic){return (FTMOOcoPairMagic>0 && magic==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && magic==FTMOOcoPairMagic2);}
void FTMOResizePendings(const long by_magic) {   // after a market entry: every breakout stop order must fit the room left (minimum lot floor)
   ulong tk[];int n=0;
   for(int k=0;k<OrdersTotal();k++){ulong o=OrderGetTicket(k);if(o==0)continue;if(!FTMOPendingManaged(OrderGetInteger(ORDER_MAGIC)))continue;ArrayResize(tk,n+1);tk[n++]=o;}
   for(int k=0;k<n;k++) {
      if(!OrderSelect(tk[k]))continue;
      string s=OrderGetString(ORDER_SYMBOL);ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);double sl=OrderGetDouble(ORDER_SL),px=OrderGetDouble(ORDER_PRICE_OPEN),vol=OrderGetDouble(ORDER_VOLUME_CURRENT),unit=0;
      if(sl<=0 || !FTMOUnitRisk(s,FTMOMarketType(ot),px,sl,unit) || unit<=0)continue;
      double room=0;if(!FTMORoomFor(s,room))continue;
      double st=SymbolInfoDouble(s,SYMBOL_VOLUME_STEP),mn=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),v2=FTMOLotsDown(MathMax(room,0)/unit,st);if(v2<mn)v2=mn;
      if(vol<=v2+1e-9)continue;
      MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_PENDING;q.symbol=s;q.type=ot;q.price=px;q.sl=sl;q.tp=OrderGetDouble(ORDER_TP);q.volume=v2;
      q.magic=(ulong)OrderGetInteger(ORDER_MAGIC);q.comment=OrderGetString(ORDER_COMMENT);q.type_time=(ENUM_ORDER_TYPE_TIME)OrderGetInteger(ORDER_TYPE_TIME);q.expiration=(datetime)OrderGetInteger(ORDER_TIME_EXPIRATION);
      q.type_filling=(ENUM_ORDER_TYPE_FILLING)OrderGetInteger(ORDER_TYPE_FILLING);
      MqlTradeRequest d={};MqlTradeResult dr={};d.action=TRADE_ACTION_REMOVE;d.order=tk[k];
      if(!OrderSend(d,dr) || dr.retcode!=TRADE_RETCODE_DONE){PrintFormat("Calyx guard: pending resize: could not delete #%I64u (%d)",tk[k],dr.retcode);continue;}
      bool dup=false;for(int j=0;j<OrdersTotal();j++){ulong o=OrderGetTicket(j);if(o>0 && OrderGetInteger(ORDER_MAGIC)==(long)q.magic && OrderGetString(ORDER_SYMBOL)==s && OrderGetInteger(ORDER_TYPE)==ot)dup=true;}
      bool ok=dup || (OrderSend(q,res) && (res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_PLACED));
      string msg=StringFormat("pending resize: %s magic %I64d %s %.2f -> %.2f lots (risk %.2f -> %.2f, room %.2f) after an entry by magic %I64d: %s",s,(long)q.magic,EnumToString(ot),vol,v2,unit*vol,unit*v2,room,by_magic,ok?"done":"PLACE FAILED "+IntegerToString(res.retcode));
      Print("Calyx guard: ",msg);FTMOLogEntry("PENDING RESIZED",msg);
   }
}
"""


def guard(g):
    g = sub1(g, 'input bool   FTMOShrinkToFit=false;',
             'input bool   FTMOPendingNoRisk=false;     // 2026-12-30 owner: pending orders do not count in the risk caps until they fill; market entries come first, breakout stop orders are resized to the room left\n'
             'input bool   FTMOShrinkToFit=false;')
    # 1. exposure: pending orders not counted
    g = sub1(g, '   for(int k=0;k<OrdersTotal();k++) {   // 2026-12-09: a STOP order with an SL is counted as open risk; any other pending order fails closed (old rule)\n',
             '   for(int k=0;k<(FTMOPendingNoRisk?0:OrdersTotal());k++) {   // 2026-12-09: a STOP order with an SL is counted as open risk; 2026-12-30: FTMOPendingNoRisk = not counted until filled\n')
    # 3. placement of a breakout stop order: min(selected risk, room left), minimum lot floor
    g = sub1(g, '      double fv=FTMOLotsDown(MathMin(FTMOAllocationBudget()/fu,fmx),fst);if(fv<fmn-1e-9)fv=fmn;\n',
             '      double fv=FTMOLotsDown(MathMin(FTMOAllocationBudget()/fu,fmx),fst);\n'
             '      if(FTMOPendingNoRisk){double froom=0;if(FTMORoomFor(r.symbol,froom))fv=MathMin(fv,FTMOLotsDown(MathMax(froom,0)/fu,fst));}   // 2026-12-30: fit the room left\n'
             '      if(fv<fmn-1e-9)fv=fmn;\n')
    g = sub1(g, 'bool FTMOAdmit(MqlTradeRequest &r,MqlTradeResult &result) {\n', FUNCS + 'bool FTMOAdmit(MqlTradeRequest &r,MqlTradeResult &result) {\n')
    # 2. after a market entry fill: resize the breakout stop orders
    a = '      PrintFormat("FTMO 1-Step fill: %s %.3f lots; planned stop-risk cap %.2f %s. Gaps/costs may exceed it.",r.symbol,r.volume,FTMORiskCap(),FTMOExpectedCurrency);\n'
    g = sub1(g, a, a + '      if(FTMOPendingNoRisk && r.action==TRADE_ACTION_DEAL){Sleep(200);FTMOResizePendings((long)r.magic);}   // 2026-12-30 owner: the new trade first, pending orders resized to the room left\n')
    return g


P_OLD = "    [ValidateSet('','ON','OFF')][string]$DailyLimits='',\n"
P_NEW = P_OLD + "    [ValidateSet('','ON','OFF')][string]$PendingRule='',\n"
I_OLD = "    if($DailyLimits -eq 'OFF'){$inputs['FirmMaxEntriesPerDay']='0';$inputs['FirmMaxLossesPerDay']='0'}"


def installer(s):
    s = s.replace('\r\n', '\n')
    if '$PendingRule' in s: return s.replace('\n', '\r\n')
    s = sub1(s, P_OLD, P_NEW)
    i = s.index(I_OLD); j = s.index('\n', i)
    s = s[:j + 1] + "    if($PendingRule -eq 'ON'){$inputs['FTMOPendingNoRisk']='true'}   # 2026-12-30 owner: pending orders not counted until filled; breakout stops resized to the room left\n" + s[j + 1:]
    return s.replace('\n', '\r\n')
