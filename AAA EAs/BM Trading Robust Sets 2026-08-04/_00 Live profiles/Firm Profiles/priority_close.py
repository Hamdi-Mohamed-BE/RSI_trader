"""2026-12-30 owner: "let's build the profile with P5 (ranked by average R) ... in new bat files under steady profile 1 click bats".
Evidence: Current vs Steady 2026-12-30 (PLAN_PRIORITY.md, P5_DETAIL.json, P5_CHECKS.json). Owner decision AGAINST the frozen checks: P5 failed the untouched 2017-2020 check
(challenges lost 8.7 -> 15.7%, funded lost 79 -> 100%) and the profit-factor ranking check (funded lost 68%); disclosed.
Guard (defaults = old behaviour, inputs OFF):
  FTMOPriorityClose=false   true = when an entry does not fit the room left (total open-risk cap / symbol cap / daily reserve [/ floor buffer]), close OTHER EAs' open
                            positions with a LOWER rank whose open profit (profit + swap) is >= FTMOPriorityMinR x their initial stop risk, lowest rank first, one at a
                            time, until the entry fits at full size; then the normal shrink-to-fit applies. Manual trades / EAs not in the rank list are never closed.
  FTMOPriorityRanks=""      "magic:rank,magic:rank,..." (higher = better); the installer writes it from the profile's ranking (2022-23 average R per trade)
  FTMOPriorityMinR=0.5
Only market entries through the guard checks use it (Gold / BTC breakout stop orders skip the guard, as in the simulation). Inside the guard's account lock.
Installer: -PriorityClose ON|OFF ('' = OFF). Steady ranking by slug below.
2026-12-30 owner (later): "update the new bat to only priority the 3 EAs i agreed on" = only Morning Momentum, Overnight Bias ORB and NEB may close other EAs' trades
(they rank 100 each, so they never close each other); new guard input FTMOPriorityTriggerMin (default -1000000 = any ranked EA; installer 100). Evidence P5_THREE.json
(Current vs Steady 2026-12-30/p5three.py): 2022-25 starts 3 y mean $211.0k vs $181.7k installed, 2026 path $77.9k vs $77.7k; 2020-21 starts funded lost 90.8% vs 36.6% (disclosed)."""
STEADY_RANK = {'nq-box-b2': 14, 'morning-momentum': 100, 'nasdaq-efficiency-breakout': 100, 'usdjpy-gotobi': 11, 'overnight-bias-orb': 100, 'orb-volume-profile-volume-confirmed': 9,
               'usdjpy-london-open-momentum': 8, 'donchian-scalper': 7, 'nasdaq-5m-candle-momentum': 6, 'gold-breakout-ql': 5, 'xau-rsi-vwap': 4, 'btc-gold-breakout': 3,
               'range-breakout-gold': 2, 'us100-selective-orb-v3': 1}


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


FUNCS = r"""int FTMOPriorityRank(const long magic) {   // 2026-12-30 P5: rank from FTMOPriorityRanks ("magic:rank,..."), -1000000 = not ranked
   string parts[];int n=StringSplit(FTMOPriorityRanks,',',parts);
   for(int i=0;i<n;i++){string kv[];if(StringSplit(parts[i],':',kv)==2 && StringToInteger(kv[0])==magic)return (int)StringToInteger(kv[1]);}
   return -1000000;
}
double FTMOPositionInitialRisk() {   // selected position: initial stop risk (money), the same value the exposure check uses
   long id=PositionGetInteger(POSITION_IDENTIFIER);string key=FTMOKey("R_"+IntegerToString(id));
   if(GlobalVariableCheck(key) && GlobalVariableGet(key)>0)return GlobalVariableGet(key);
   double original_sl=HistoryOrderSelect((ulong)id)?HistoryOrderGetDouble((ulong)id,ORDER_SL):0,unit=0;
   if(!FTMOUnitRisk(PositionGetString(POSITION_SYMBOL),(ENUM_ORDER_TYPE)PositionGetInteger(POSITION_TYPE),PositionGetDouble(POSITION_PRICE_OPEN),original_sl,unit))return 0;
   return unit*PositionGetDouble(POSITION_VOLUME);
}
ulong FTMOPriorityVictim(const int own) {   // lowest-ranked other-EA position below this rank with open profit >= FTMOPriorityMinR x its initial risk
   ulong best=0;int br=own;
   for(int i=0;i<PositionsTotal();i++) {
      ulong t=PositionGetTicket(i);if(t==0)continue;
      int rk=FTMOPriorityRank(PositionGetInteger(POSITION_MAGIC));if(rk<=-1000000 || rk>=own)continue;
      double ir=FTMOPositionInitialRisk();if(ir<=0)continue;
      if(PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP)<FTMOPriorityMinR*ir-1e-7)continue;
      if(best==0 || rk<br){best=t;br=rk;}
   }
   return best;
}
bool FTMOPriorityCloseOne(const ulong t,const long by_magic) {
   if(!PositionSelectByTicket(t))return false;
   MqlTradeRequest q={};MqlTradeResult res={};q.action=TRADE_ACTION_DEAL;q.position=t;q.symbol=PositionGetString(POSITION_SYMBOL);q.volume=PositionGetDouble(POSITION_VOLUME);
   q.magic=PositionGetInteger(POSITION_MAGIC);q.deviation=50;q.comment="priority close";MqlTick tk={};if(!SymbolInfoTick(q.symbol,tk))return false;
   if(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY){q.type=ORDER_TYPE_SELL;q.price=tk.bid;}else{q.type=ORDER_TYPE_BUY;q.price=tk.ask;}
   q.type_filling=ORDER_FILLING_IOC;if(!FTMOMarketFilling(q.symbol,q.type_filling))return false;
   double pr=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP),ir=FTMOPositionInitialRisk();long vm=(long)q.magic;string vs=q.symbol;
   bool ok=OrderSend(q,res) && (res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_DONE_PARTIAL);
   string msg=StringFormat("priority close: magic %I64d %s position #%I64u (+%.2f = %.2fR) closed to make room for magic %I64d: %s",vm,vs,t,pr,ir>0?pr/ir:0,by_magic,ok?"done":"FAILED "+IntegerToString(res.retcode));
   Print("Calyx guard: ",msg);FTMOLogEntry("PRIORITY CLOSE",msg);return ok;
}
"""


def guard(g):
    g = sub1(g, 'input bool   FTMOShrinkToFit=false;',
             'input bool   FTMOPriorityClose=false;     // 2026-12-30 owner (P5): close lower-ranked OTHER EA positions at >= FTMOPriorityMinR open profit to make room for this entry\n'
             'input string FTMOPriorityRanks="";        // "magic:rank,..." higher = better (installer: 2022-23 average R per trade)\n'
             'input double FTMOPriorityMinR=0.5;        // only positions with open profit >= this x their initial stop risk are closed\n'
             'input int    FTMOPriorityTriggerMin=-1000000;   // only EAs ranked >= this may close others (installer 100 = Morning Momentum, ONB, NEB only)\n'
             'input bool   FTMOShrinkToFit=false;')
    g = sub1(g, 'bool FTMOAdmit(MqlTradeRequest &r,MqlTradeResult &result) {\n', FUNCS + 'bool FTMOAdmit(MqlTradeRequest &r,MqlTradeResult &result) {\n')
    a = '   if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");\n   if(FTMOShrinkToFit) {'
    g = sub1(g, a, '   if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");\n'
             '   if(FTMOPriorityClose && !ftmo_dry && !stop_order) {   // 2026-12-30 owner (P5): free room by closing lower-ranked winners (>= FTMOPriorityMinR), lowest rank first\n'
             '      int own=FTMOPriorityRank((long)r.magic);\n'
             '      for(int pass=0;pass<12 && own>-1000000 && own>=FTMOPriorityTriggerMin;pass++) {\n'
             '         double pb=MathMin(equity,balance-reserve);\n'
             '         double proom=MathMin(FTMOTotalRiskCap()-total,MathMin(FTMOSymbolRiskCap()-same,FTMODailyReserve()-(anchor-pb)));\n'
             '         if(FTMO1FloorStop)proom=MathMin(proom,pb-FTMOEquityBuffer());\n'
             '         if(risk<=proom+1e-7)break;\n'
             '         ulong vt=FTMOPriorityVictim(own);if(vt==0)break;\n'
             '         if(!FTMOPriorityCloseOne(vt,(long)r.magic))break;\n'
             '         Sleep(300);equity=AccountInfoDouble(ACCOUNT_EQUITY);balance=AccountInfoDouble(ACCOUNT_BALANCE);\n'
             '         if(!FTMOExposure(r.symbol,total,same,reserve))return FTMOReject(result,"unprotected/unknown exposure or pending order");\n'
             '      }\n'
             '   }\n'
             '   if(FTMOShrinkToFit) {')
    return g


P_OLD = "    [ValidateSet('','ON','OFF')][string]$DailyLimits='',\n"
P_NEW = P_OLD + "    [ValidateSet('','ON','OFF')][string]$PriorityClose='',\n"
I_OLD = "    if($DailyLimits -eq 'OFF'){$inputs['FirmMaxEntriesPerDay']='0';$inputs['FirmMaxLossesPerDay']='0'}"


def installer(s, ranks):
    s = s.replace('\r\n', '\n')
    if '$PriorityClose' in s: return s.replace('\n', '\r\n')
    s = sub1(s, P_OLD, P_NEW)
    rk = '@{' + ';'.join(f"'{k}'={v}" for k, v in ranks.items()) + '}'
    i = s.index(I_OLD); j = s.index('\n', i)
    s = (s[:j + 1] + "    if($PriorityClose -eq 'ON'){$prk=" + rk + ";$inputs['FTMOPriorityClose']='true';$inputs['FTMOPriorityMinR']='0.5';$inputs['FTMOPriorityTriggerMin']='100';"
         "$inputs['FTMOPriorityRanks']=(@($manifest.entries | Where-Object { $prk.ContainsKey([string]$_.slug) } | ForEach-Object { [string]$_.magic+':'+[string]$prk[[string]$_.slug] }) -join ',')}   # 2026-12-30 owner: P5 priority close\n"
         + s[j + 1:])
    return s.replace('\n', '\r\n')
