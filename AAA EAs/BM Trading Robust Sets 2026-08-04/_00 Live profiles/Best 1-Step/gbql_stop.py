"""Best 1-Step FTMO 1-Step guard: real STOP orders for Gold Breakout QL (owner 2026-12-09: "use old version but with buy stops").

Before: the guard admitted market entries only, and ANY pending order on the account made every bot's entry fail closed
("unprotected/unknown exposure or pending order"); so the guarded Gold Breakout held its level inside the EA (InpVirtualStop) and
bought at market. Its own Lots() also returned 0 below the broker minimum lot, so the guard's minimum-lot fallback was never reached
(no trade at all on a ~$10k account when 5 x ATR(M30) > budget).

After (guard inputs, default = old behaviour; only the Gold Breakout chart sets them):
  FTMOAllowStopOrders=true  that chart may place BUY_STOP / SELL_STOP orders with an SL. Each order passes EVERY entry check at
                            placement (size / min-lot multiple / risk caps / daily reserve / floor / best day / target / news /
                            no-opposite / margin / latches), sized by the guard, with the level as the risk price.
  every chart               an existing STOP order with an SL counts as open risk (total / symbol / reserve) instead of blocking;
                            any other pending order (limit, stop-limit, no SL) still fails closed as before.
  FTMOStopOrderMagic        on every tick the chart deletes its own stop orders when the account is latched (breach / day stop /
                            uncertain execution), today's loss reaches the daily reserve or today's profit reaches the best-day cap.
  Gold Breakout (v1.21, InpSameLevel 2): a same-price order is KEPT (no delete / re-create each 30 min) while a dry run of every
                            guard check still admits it at its own volume; otherwise it is deleted and re-placed only if admitted.
  Gold Breakout Lots(): below the broker minimum lot it asks for the minimum lot; the guard trades it only if it risks
                            <= FTMOMinLotMaxMultiple x the per-entry cap (installer -MinLot; Ready for FTMO 1.5).
Remaining exposure: a broker-side fill between checks is not re-checked at the fill instant (gaps / fast moves)."""


def sub1(text, old, new):
    assert text.count(old) == 1, ('pattern not unique / missing', old[:90])
    return text.replace(old, new)


def guard(g):
    g = sub1(g, 'input bool   FTMOAcceptWithdrawals=true;',
             'input bool   FTMOAllowStopOrders=false; // 2026-12-09: true on the Gold Breakout chart only: BUY / SELL STOP orders with an SL pass every entry check at placement and count as open risk\n'
             'input long   FTMOStopOrderMagic=0;      // 2026-12-09: that chart deletes its own stop orders (this magic) when latched / at the daily reserve / at the best-day cap\n'
             'input bool   FTMOStopOrdersNoChecks=false; // 2026-12-09 owner "always placed no matter what": that chart\'s stop orders skip EVERY guard check (size = selected risk, else the broker minimum lot) and are never deleted by the guard\n'
             'input bool   FTMOAcceptWithdrawals=true;')
    g = sub1(g, 'bool FTMOExposure(const string symbol,double &total,double &same,double &reserve) {\n   total=0;same=0;reserve=0;\n   if(OrdersTotal()>0)return false;\n',
             'long ftmo_exclude_order=0;   // 2026-12-09: dry-run re-check of an existing stop order leaves its own risk out\n'
             'bool ftmo_dry=false;\n'
             'ENUM_ORDER_TYPE FTMOMarketType(const ENUM_ORDER_TYPE t){return t==ORDER_TYPE_BUY_STOP?ORDER_TYPE_BUY:(t==ORDER_TYPE_SELL_STOP?ORDER_TYPE_SELL:t);}\n'
             'bool FTMOFreeStop(const MqlTradeRequest &q){return FTMOAllowStopOrders && FTMOStopOrdersNoChecks && q.action==TRADE_ACTION_PENDING && q.position==0 && (q.type==ORDER_TYPE_BUY_STOP || q.type==ORDER_TYPE_SELL_STOP);}\n'
             'bool FTMOExposure(const string symbol,double &total,double &same,double &reserve) {\n   total=0;same=0;reserve=0;\n'
             '   for(int k=0;k<OrdersTotal();k++) {   // 2026-12-09: a STOP order with an SL is counted as open risk; any other pending order fails closed (old rule)\n'
             '      ulong o=OrderGetTicket(k);if(o==0)return false;\n'
             '      if((long)o==ftmo_exclude_order)continue;\n'
             '      ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);\n'
             '      if(ot!=ORDER_TYPE_BUY_STOP && ot!=ORDER_TYPE_SELL_STOP)return false;\n'
             '      string os=OrderGetString(ORDER_SYMBOL);double ov=OrderGetDouble(ORDER_VOLUME_CURRENT),ou=0;\n'
             '      if(ov<=0 || !FTMOUnitRisk(os,FTMOMarketType(ot),OrderGetDouble(ORDER_PRICE_OPEN),OrderGetDouble(ORDER_SL),ou))return false;\n'
             '      double ol=ou*ov;total+=ol;if(os==symbol)same+=ol;reserve+=ol*1.25+FTMOReferenceBalance*0.0005;\n'
             '   }\n')
    g = sub1(g, '   if(r.action!=TRADE_ACTION_DEAL || r.position!=0 ||\n      (r.type!=ORDER_TYPE_BUY && r.type!=ORDER_TYPE_SELL))return FTMOReject(result,"unsupported entry type");\n',
             '   bool stop_order=FTMOAllowStopOrders && r.action==TRADE_ACTION_PENDING && r.position==0 && (r.type==ORDER_TYPE_BUY_STOP || r.type==ORDER_TYPE_SELL_STOP);   // 2026-12-09\n'
             '   if(!stop_order && (r.action!=TRADE_ACTION_DEAL || r.position!=0 ||\n      (r.type!=ORDER_TYPE_BUY && r.type!=ORDER_TYPE_SELL)))return FTMOReject(result,"unsupported entry type");\n'
             '   ENUM_ORDER_TYPE mt=FTMOMarketType(r.type);\n'
             '   if(FTMOFreeStop(r)) {   // owner 2026-12-09: no guard checks; size = selected risk (FTMOAllocationBudget), below the broker minimum lot = the minimum lot\n'
             '      double fu=0;if(!FTMOUnitRisk(r.symbol,mt,r.price,r.sl,fu))return FTMOReject(result,"missing/invalid SL");\n'
             '      double fst=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_STEP),fmn=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),fmx=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MAX);\n'
             '      double fv=FTMOLotsDown(MathMin(FTMOAllocationBudget()/fu,fmx),fst);if(fv<fmn-1e-9)fv=fmn;\n'
             '      r.volume=fv;PrintFormat("FTMO 1-Step: stop order without guard checks, %.2f lots, risk %.2f vs selected %.2f",fv,fu*fv,FTMOAllocationBudget());return true;\n'
             '   }\n')
    g = sub1(g, '   double price=r.type==ORDER_TYPE_BUY?tick.ask:tick.bid,unit=0;\n   if(!FTMOUnitRisk(r.symbol,r.type,price,r.sl,unit))',
             '   double price=mt==ORDER_TYPE_BUY?tick.ask:tick.bid,unit=0;\n'
             '   if(stop_order) {   // the level is the risk price; a level already passed is refused (the EA re-places on its next bar)\n'
             '      if(r.price<=0 || (mt==ORDER_TYPE_BUY?r.price<=tick.ask:r.price>=tick.bid))return FTMOReject(result,"stop level already passed");\n'
             '      price=r.price;\n'
             '   }\n'
             '   if(!FTMOUnitRisk(r.symbol,mt,price,r.sl,unit))')
    g = sub1(g, 'if(!OrderCalcMargin(r.type,r.symbol,volume,price,margin)', 'if(!OrderCalcMargin(mt,r.symbol,volume,price,margin)')
    g = sub1(g, '   if(GlobalVariableCheck(last) && TimeLocal()<GlobalVariableGet(last))return FTMOReject(result,"entry reconciliation wait");\n   GlobalVariableSet(last,(double)(TimeLocal()+3));\n   r.volume=volume;r.price=price;return true;',
             '   if(!ftmo_dry && GlobalVariableCheck(last) && TimeLocal()<GlobalVariableGet(last))return FTMOReject(result,"entry reconciliation wait");\n'
             '   if(!ftmo_dry)GlobalVariableSet(last,(double)(TimeLocal()+3));\n   r.volume=volume;if(!stop_order)r.price=price;return true;')
    g = sub1(g, '   bool filled=sent && (result.retcode==TRADE_RETCODE_DONE || result.retcode==TRADE_RETCODE_DONE_PARTIAL);',
             '   bool filled=sent && (result.retcode==TRADE_RETCODE_DONE || result.retcode==TRADE_RETCODE_DONE_PARTIAL ||\n'
             '                        (r.action==TRADE_ACTION_PENDING && result.retcode==TRADE_RETCODE_PLACED));   // 2026-12-09: a placed stop order is a success, not an uncertain execution')
    g = sub1(g, 'FTMOUnitRisk(r.symbol,r.type,result.price>0?result.price:r.price,r.sl,unit)',
             'FTMOUnitRisk(r.symbol,FTMOMarketType(r.type),r.action==TRADE_ACTION_PENDING?r.price:(result.price>0?result.price:r.price),r.sl,unit)')
    g = sub1(g, '   if(entry && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol))', '   if(entry && !FTMOFreeStop(r) && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol))')
    g = sub1(g, '   if(entry && InpCalyxNoOpposite && CNO_OppositeOpen(r.symbol,CNO_Dir(r.type)))', '   if(entry && !FTMOFreeStop(r) && InpCalyxNoOpposite && CNO_OppositeOpen(r.symbol,CNO_Dir(r.type)))')
    g = sub1(g, 'int FTMOInit() {',
             '// 2026-12-09: dry run of every entry check on an existing own stop order (its own risk excluded); false = delete it\n'
             'bool FTMOStopStillAdmitted(const ulong ticket) {\n'
             '   if(FTMOAllowStopOrders && FTMOStopOrdersNoChecks)return true;   // owner 2026-12-09: never deleted by the guard\n'
             '   if(!FTMOAllowStopOrders || !FTMOAccountOK() || !OrderSelect(ticket))return false;\n'
             '   MqlTradeRequest q={};MqlTradeResult res={};\n'
             '   q.action=TRADE_ACTION_PENDING;q.symbol=OrderGetString(ORDER_SYMBOL);q.type=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);\n'
             '   q.volume=OrderGetDouble(ORDER_VOLUME_CURRENT);q.price=OrderGetDouble(ORDER_PRICE_OPEN);q.sl=OrderGetDouble(ORDER_SL);q.tp=OrderGetDouble(ORDER_TP);\n'
             '   double held=q.volume;\n'
             '   if(InpCalyxNewsBlock && CNO_NewsBlocked(q.symbol))return false;\n'
             '   if(InpCalyxNoOpposite && CNO_OppositeOpen(q.symbol,CNO_Dir(q.type)))return false;\n'
             '   ftmo_exclude_order=(long)ticket;ftmo_dry=true;\n'
             '   bool ok=FTMOAdmit(q,res);\n'
             '   ftmo_exclude_order=0;ftmo_dry=false;\n'
             '   if(!ok)Print("FTMO 1-Step: stop order #",ticket," no longer admitted (",res.comment,"); deleting it");\n'
             '   return ok && q.volume>=held-1e-9;\n'
             '}\n'
             'datetime ftmo_stop_del_try=0;\n'
             'void FTMODeleteOwnStops(const string why) {\n'
             '   if(TimeLocal()-ftmo_stop_del_try<5)return;\n'
             '   ftmo_stop_del_try=TimeLocal();\n'
             '   for(int k=OrdersTotal()-1;k>=0;k--) {\n'
             '      ulong o=OrderGetTicket(k);if(o==0)continue;\n'
             '      if(OrderGetString(ORDER_SYMBOL)!=_Symbol || OrderGetInteger(ORDER_MAGIC)!=FTMOStopOrderMagic)continue;\n'
             '      ENUM_ORDER_TYPE ot=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);if(ot!=ORDER_TYPE_BUY_STOP && ot!=ORDER_TYPE_SELL_STOP)continue;\n'
             '      MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_REMOVE;q.order=o;\n'
             '      if(OrderSend(q,res))Print("FTMO 1-Step: deleted stop order #",o," (",why,")");\n'
             '      else Print("FTMO 1-Step: could not delete stop order #",o," (",why,"), retcode ",res.retcode);\n'
             '   }\n'
             '}\n'
             '// every tick on the stop-order chart (not throttled by the shared POLL key): latches, daily reserve and best-day cap\n'
             'void FTMOStopTickCheck(const datetime utc) {\n'
             '   bool own=false;\n'
             '   for(int k=0;k<OrdersTotal() && !own;k++){ulong o=OrderGetTicket(k);if(o>0 && OrderGetString(ORDER_SYMBOL)==_Symbol && OrderGetInteger(ORDER_MAGIC)==FTMOStopOrderMagic)own=true;}\n'
             '   if(!own)return;\n'
             '   int day=FTMODay(utc);string anchorKey=FTMOKey("ANCHOR_"+IntegerToString(day));\n'
             '   double equity=AccountInfoDouble(ACCOUNT_EQUITY);\n'
             '   if(GlobalVariableCheck(FTMOKey("BREACHED")) || GlobalVariableCheck(FTMOKey("STOP_"+IntegerToString(day))) || GlobalVariableCheck(FTMOKey("UNCERTAIN"))){FTMODeleteOwnStops("latched loss stop / uncertain execution");return;}\n'
             '   if(!GlobalVariableCheck(anchorKey))return;   // the throttled pulse has not stored today\'s anchor yet; the per-bar dry run still applies\n'
             '   double anchor=GlobalVariableGet(anchorKey);\n'
             '   if(equity<=anchor-FTMODailyReserve()){FTMODeleteOwnStops("daily reserve reached");return;}\n'
             '   if(FTMO1BestDayCapPercent>0 && equity-anchor>=FTMOInitial()*FTMO1BestDayCapPercent/100.0)FTMODeleteOwnStops("best-day cap reached today");\n'
             '}\n'
             'int FTMOInit() {')
    g = sub1(g, '   if(!FTMOClock(offset,utc))return true;\n   string poll=FTMOKey("POLL");',
             '   if(!FTMOClock(offset,utc))return true;\n'
             '   if(FTMOAllowStopOrders && !FTMOStopOrdersNoChecks && FTMOStopOrderMagic>0)FTMOStopTickCheck(utc);   // 2026-12-09\n'
             '   string poll=FTMOKey("POLL");')
    return open_risk(g)


def open_risk(g):
    """Owner 2026-12-09: "it should place the order as long as the open risk does not exceed the 2.5% if all stop losses hit".
    Pending orders never block: with an SL they count as risk (any type), without an SL they are not exposure until they fill.
    Manual positions whose SL was added after the fill use the current SL. Total open risk = exact loss at every SL (no 1.25x /
    0.05% padding) <= FTMOOpenRiskPercent (2.5) of the reference balance; the daily-loss and floor checks use the same exact sum.
    A POSITION without an SL still blocks new entries (its loss is unlimited)."""
    g = sub1(g, 'input double FTMOTotalRiskMultiple=4.5;',
             'input double FTMOOpenRiskPercent=2.5;   // 2026-12-09 owner: total loss if EVERY stop loss (positions + pending orders) is hit <= this % of the reference balance; 0 = use FTMOTotalRiskMultiple\ninput double FTMOTotalRiskMultiple=4.5;')
    g = sub1(g, 'double FTMOTotalRiskCap(){return FTMOTotalRiskMultiple<=0?DBL_MAX:',
             'double FTMOTotalRiskCap(){if(FTMOOpenRiskPercent>0)return FTMOReferenceBalance*FTMOOpenRiskPercent/100.0;return FTMOTotalRiskMultiple<=0?DBL_MAX:')
    g = sub1(g, 'ENUM_ORDER_TYPE FTMOMarketType(const ENUM_ORDER_TYPE t){return t==ORDER_TYPE_BUY_STOP?ORDER_TYPE_BUY:(t==ORDER_TYPE_SELL_STOP?ORDER_TYPE_SELL:t);}',
             'ENUM_ORDER_TYPE FTMOMarketType(const ENUM_ORDER_TYPE t){if(t==ORDER_TYPE_BUY_STOP || t==ORDER_TYPE_BUY_LIMIT || t==ORDER_TYPE_BUY_STOP_LIMIT)return ORDER_TYPE_BUY;if(t==ORDER_TYPE_SELL_STOP || t==ORDER_TYPE_SELL_LIMIT || t==ORDER_TYPE_SELL_STOP_LIMIT)return ORDER_TYPE_SELL;return t;}')
    g = sub1(g, '      if(ot!=ORDER_TYPE_BUY_STOP && ot!=ORDER_TYPE_SELL_STOP)return false;\n',
             '      ENUM_ORDER_TYPE omt=FTMOMarketType(ot);\n'
             '      if((omt!=ORDER_TYPE_BUY && omt!=ORDER_TYPE_SELL) || OrderGetDouble(ORDER_SL)<=0)continue;   // 2026-12-09 owner: a pending order never blocks; without an SL it is not exposure until it fills\n')
    g = sub1(g, '      if(ov<=0 || !FTMOUnitRisk(os,FTMOMarketType(ot),OrderGetDouble(ORDER_PRICE_OPEN),OrderGetDouble(ORDER_SL),ou))return false;\n'
                '      double ol=ou*ov;total+=ol;if(os==symbol)same+=ol;reserve+=ol*1.25+FTMOReferenceBalance*0.0005;\n',
             '      double opx=(ot==ORDER_TYPE_BUY_STOP_LIMIT || ot==ORDER_TYPE_SELL_STOP_LIMIT)?OrderGetDouble(ORDER_PRICE_STOPLIMIT):OrderGetDouble(ORDER_PRICE_OPEN);\n'
             '      if(ov<=0 || !FTMOUnitRisk(os,omt,opx,OrderGetDouble(ORDER_SL),ou))continue;   // SL not on the loss side: no loss at the stop\n'
             '      double ol=ou*ov;total+=ol;if(os==symbol)same+=ol;reserve+=ol;   // exact loss at the stop\n')
    g = sub1(g, '         if(!HistoryOrderSelect((ulong)id))return false;\n         double original_sl=HistoryOrderGetDouble((ulong)id,ORDER_SL),unit=0;\n',
             '         double original_sl=HistoryOrderSelect((ulong)id)?HistoryOrderGetDouble((ulong)id,ORDER_SL):0,unit=0;\n')
    g = sub1(g, '         if(!FTMOUnitRisk(s,type,PositionGetDouble(POSITION_PRICE_OPEN),original_sl,unit))return false;\n',
             '         if(!FTMOUnitRisk(s,type,PositionGetDouble(POSITION_PRICE_OPEN),original_sl,unit) &&   // 2026-12-09: manual trade, SL added after the fill\n'
             '            !FTMOUnitRisk(s,type,PositionGetDouble(POSITION_PRICE_OPEN),PositionGetDouble(POSITION_SL),unit))unit=0;   // SL already in profit: no loss at the stop\n')
    g = sub1(g, 'reserve+=loss*1.25+MathMax(0,-PositionGetDouble(POSITION_SWAP))+FTMOReferenceBalance*0.0005;',
             'reserve+=loss+MathMax(0,-PositionGetDouble(POSITION_SWAP));   // 2026-12-09: exact loss at the stop')
    g = sub1(g, 'double projected=MathMin(equity,balance-reserve)-risk*1.25-FTMOReferenceBalance*0.0005;',
             'double projected=MathMin(equity,balance-reserve)-risk;   // 2026-12-09 owner: exact loss if every stop is hit')
    return g


def gbql(t):
    """Gold Breakout v1.21 source, FTMO guarded build only."""
    t = sub1(t, '   return (v < mn ? 0.0 : v);',
             '   if(raw <= 0.0) return 0.0;\n'
             '   if(v < mn - 1e-12) return mn;   // Best 1-Step FTMO 2026-12-09: ask for the broker minimum lot; the guard trades it only if it risks <= FTMOMinLotMaxMultiple x the cap\n'
             '   return v;')
    t = sub1(t, '         if(samesl && MathAbs(OrderGetDouble(ORDER_VOLUME_CURRENT) - v) < 1e-9) return;',
             '         bool keep = FTMOStopStillAdmitted(ot);   // Best 1-Step FTMO 2026-12-09: same level -> keep the real stop only while every guard check still admits it\n'
             '         if(keep && samesl && MathAbs(OrderGetDouble(ORDER_VOLUME_CURRENT) - v) < 1e-9) return;')
    t = sub1(t, '         if(InpSameLevel == 2) return;', '         if(keep && InpSameLevel == 2) return;')
    if 'void Together(' in t:   # 2026-12-10 Together: each side's same-level order is kept only while the guard still admits it
        t = sub1(t, '      if(OrderSelect(ot) && MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - level) < _Point && InpSameLevel == 2) return;',
                 '      if(OrderSelect(ot) && MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - level) < _Point && InpSameLevel == 2 && FTMOStopStillAdmitted(ot)) return;')
    return t
