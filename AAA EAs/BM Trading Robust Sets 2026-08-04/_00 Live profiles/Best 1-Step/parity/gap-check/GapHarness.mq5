// TEST-ONLY harness (never installed). 2026-12-30 owner: FTMO "gap trading" block (gap_block.py). Drives the real Best Plus 16 guard (test copy: tester allowed,
// install inputs -> variables, gap_block.py applied). XAUUSD, $100k. The helper's mark is set by hand: global CGB_<symbol> = expiry (server time). Prints CHECK lines.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}
#include "CalyxFTMOGuard.mqh"
bool done = false;
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
void Mark(string sym, int secs) { GlobalVariableSet("CGB_" + sym, (double)(TimeCurrent() + secs)); }
void Unmark(string sym) { GlobalVariableDel("CGB_" + sym); }
bool Buy(long magic, double vol, double sl_pts, string &why, ulong &pos)
  {
   GlobalVariableDel(FTMOKey("ENTRY_WAIT")); GlobalVariableDel(FTMOKey("EW_" + IntegerToString(magic)));
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = ORDER_TYPE_BUY; r.price = t.ask; r.sl = t.ask - sl_pts; r.deviation = 50;
   bool ok = FTMOOrderSend(r, res) && res.retcode == TRADE_RETCODE_DONE; why = res.comment; pos = 0;
   if(ok && res.deal > 0 && HistoryDealSelect(res.deal)) pos = (ulong)HistoryDealGetInteger(res.deal, DEAL_POSITION_ID);
   return ok;
  }
bool BuyStop(long magic, double vol, double above, double sl_pts, string &why, ulong &ord)
  {
   GlobalVariableDel(FTMOKey("ENTRY_WAIT"));
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_PENDING; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = ORDER_TYPE_BUY_STOP; r.price = NormalizeDouble(t.ask + above, _Digits); r.sl = NormalizeDouble(r.price - sl_pts, _Digits); r.type_time = ORDER_TIME_GTC;
   bool ok = FTMOOrderSend(r, res) && res.retcode == TRADE_RETCODE_DONE; why = res.comment; ord = ok ? res.order : 0; return ok;
  }
bool ClosePos(ulong pos, string &why)
  {
   if(!PositionSelectByTicket(pos)) { why = "position not found"; return false; }
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.position = pos;
   r.magic = PositionGetInteger(POSITION_MAGIC); r.volume = PositionGetDouble(POSITION_VOLUME); r.type = ORDER_TYPE_SELL; r.price = t.bid; r.deviation = 50;
   bool ok = FTMOOrderSend(r, res) && res.retcode == TRADE_RETCODE_DONE; why = res.comment; return ok;
  }
int OnInit() { return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d); if(d.day_of_week != 1 || d.hour < 10 || done) return; done = true;
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0;
   string w = ""; ulong p = 0, p1 = 0, o = 0;
   FTMOAllowStopOrders = false; FTMOStopOrdersNoChecks = false;

   FTMOGapBlock = false; Mark(_Symbol, 600);
   bool a1 = Buy(301, 0.05, 20.0, w, p1);
   Check("off-ignores-mark", a1, StringFormat("FTMOGapBlock=false, %s marked: market buy %s (%s)", _Symbol, a1 ? "ADMITTED" : "REFUSED", w));

   FTMOGapBlock = true;
   bool a2 = Buy(302, 0.05, 20.0, w, p);
   Check("on-refuses-market", !a2 && StringFind(w, "gap-trading window") >= 0, StringFormat("FTMOGapBlock=true, marked: market buy %s (%s)", a2 ? "ADMITTED" : "REFUSED", w));

   bool c1 = ClosePos(p1, w);
   Check("close-allowed-in-window", c1, StringFormat("closing an open position while marked: %s (%s)", c1 ? "CLOSED" : "REFUSED", w));

   Unmark(_Symbol); Mark("USDJPY", 600);
   bool a3 = Buy(303, 0.05, 20.0, w, p);
   Check("other-symbol-mark-ignored", a3, StringFormat("only USDJPY marked: %s market buy %s (%s)", _Symbol, a3 ? "ADMITTED" : "REFUSED", w));

   Unmark("USDJPY"); GlobalVariableSet("CGB_" + _Symbol, (double)(TimeCurrent() - 1));
   bool a4 = Buy(304, 0.05, 20.0, w, p);
   Check("expired-mark-ignored", a4, StringFormat("mark expired 1 s ago (helper stopped): market buy %s (%s)", a4 ? "ADMITTED" : "REFUSED", w));

   FTMOAllowStopOrders = true; FTMOStopOrdersNoChecks = true; FTMOStopOrderMagic = 26120301; Mark(_Symbol, 600);
   bool a5 = BuyStop(26120301, 0.05, 30.0, 20.0, w, o);
   Check("no-checks-stop-refused", !a5 && StringFind(w, "gap-trading window") >= 0, StringFormat("Gold Breakout no-checks BUY STOP while marked: %s (%s)", a5 ? "PLACED" : "REFUSED", w));

   Unmark(_Symbol);
   bool a6 = BuyStop(26120301, 0.05, 30.0, 20.0, w, o);
   Check("no-checks-stop-ok-unmarked", a6, StringFormat("same BUY STOP, no mark: %s (%s)", a6 ? "PLACED" : "REFUSED", w));

   bool k1 = a6 && FTMOStopStillAdmitted(o);
   Mark(_Symbol, 600);
   bool k2 = a6 && FTMOStopStillAdmitted(o);
   Check("kept-stop-dropped-when-marked", a6 && k1 && !k2, StringFormat("kept no-checks stop #%I64u: unmarked keep=%s, marked keep=%s (expected true / false)", o, k1 ? "true" : "false", k2 ? "true" : "false"));

   FTMOGapBlock = false;
   bool k3 = a6 && FTMOStopStillAdmitted(o);
   Check("off-keeps-stop", k3, StringFormat("FTMOGapBlock=false, marked: keep=%s (expected true = old behaviour)", k3 ? "true" : "false"));
   Print("HARNESS DONE");
  }
