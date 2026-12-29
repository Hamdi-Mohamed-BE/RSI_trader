// TEST-ONLY harness (never installed). 2026-12-30 owner: P5 priority close (priority_close.py). Drives the real Steady 12 guard (test copy: tester allowed,
// install inputs -> variables). XAUUSD, $100k, 0.5% per entry, total open-risk cap 2.5% ($2,500). Prints CHECK lines.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "priority check";
int stage = 0; ulong pa = 0, pb = 0; datetime t0 = 0;
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
ulong Raw(long magic, bool buy, double vol, double sl_pts)
  {
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = buy ? ORDER_TYPE_BUY : ORDER_TYPE_SELL; r.price = buy ? t.ask : t.bid; r.sl = buy ? t.ask - sl_pts : t.bid + sl_pts; r.deviation = 50; r.type_filling = ORDER_FILLING_FOK;
   bool s = OrderSend(r, res); PrintFormat("SETUP %s magic %I64d vol %.2f sl %.1f pts -> %s %d", buy ? "buy" : "sell", magic, vol, sl_pts, s ? "ok" : "fail", res.retcode);
   if(!s) return 0; ulong id = 0; if(HistoryDealSelect(res.deal)) id = (ulong)HistoryDealGetInteger(res.deal, DEAL_POSITION_ID); return id;
  }
bool Guarded(long magic, double vol, double sl_pts, double &filled, string &why)
  {
   GlobalVariableDel(FTMOKey("ENTRY_WAIT")); GlobalVariableDel(FTMOKey("EW_" + IntegerToString(magic)));
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = ORDER_TYPE_BUY; r.price = t.ask; r.sl = t.ask - sl_pts; r.deviation = 50;
   bool ok = FTMOOrderSend(r, res) && res.retcode == TRADE_RETCODE_DONE; filled = ok ? res.volume : 0; why = res.comment; return ok;
  }
bool Open(ulong id) { return PositionSelectByTicket(id); }
double Profit(ulong id) { return PositionSelectByTicket(id) ? PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) : 0; }
double Exp() { double total = 0, same = 0, reserve = 0; FTMOExposure(_Symbol, total, same, reserve); return total; }
int OnInit() { return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d);
   if(stage == 0)
     {
      if(d.day_of_week != 1 || d.hour < 10) return;
      GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0;
      FTMOShrinkToFit = true; FTMOSymbolRiskPercent = 3.0; FTMOPriorityClose = true; FTMOPriorityMinR = 0.5;
      FTMOPriorityRanks = "86260823:1,26122601:2,926400006:4,86080709:9";   // Selective 1, Range Breakout 2, RSI VWAP 4, ORB VP VC 9 (Steady ranking)
      pa = Raw(26122601, true, 0.59, 20.0);    // rank 2, buy, $1,180 at the stop
      pb = Raw(926400006, false, 0.59, 20.0);  // rank 4, sell, $1,180 at the stop  -> total $2,360 of $2,500
      // TEST-ONLY: initial risk for the R test = $2 each (exposure still uses the real $1,180 at the stop), so +$1 open profit = +0.5R
      GlobalVariableSet(FTMOKey("R_" + IntegerToString((long)pa)), 2.0); GlobalVariableSet(FTMOKey("R_" + IntegerToString((long)pb)), 2.0);
      PrintFormat("open risk %.2f (expected 2360)", Exp()); t0 = TimeCurrent(); stage = 1; return;
     }
   if(stage == 1)   // wait until exactly one of the two is >= +0.5R ($1) and the other is losing
     {
      double a = Profit(pa), b = Profit(pb);
      if(!((a >= 1.0 && b < 0) || (b >= 1.0 && a < 0))) { if(TimeCurrent() - t0 > 8 * 3600) { Print("HARNESS TIMEOUT"); stage = 9; } return; }
      bool aw = a >= 1.0; ulong win = aw ? pa : pb, lose = aw ? pb : pa;
      PrintFormat("winner %s +%.2f, loser %.2f", aw ? "rank 2 (buy)" : "rank 4 (sell)", aw ? a : b, aw ? b : a);
      double f = 0; string w = "";
      bool a1 = Guarded(86260823, 0.25, 20.0, f, w);   // rank 1: lower than both -> nothing closed, shrinks to the $140 room
      Check("lower-rank-closes-nothing", a1 && f >= 0.059 && f <= 0.071 && Open(win) && Open(lose), StringFormat("rank 1 entry $500, room $140: %s %.2f lots (expected shrink to the room, 0.06-0.07), winner %s, loser %s",
            a1 ? "ADMITTED" : "REFUSED " + w, f, Open(win) ? "open" : "CLOSED", Open(lose) ? "open" : "CLOSED"));
      bool a2 = Guarded(86080709, 0.25, 20.0, f, w);   // rank 9: closes the winner (>= 0.5R), never the loser -> full size
      Check("higher-rank-closes-winner", a2 && f >= 0.239 && !Open(win) && Open(lose), StringFormat("rank 9 entry $500, full: %s %.2f lots (expected full size 0.24-0.25 = the 0.5% budget), winner %s, loser %s",
            a2 ? "ADMITTED" : "REFUSED " + w, f, Open(win) ? "OPEN" : "closed", Open(lose) ? "open" : "CLOSED"));
      PrintFormat("open risk %.2f (expected 1180 + shrunk + full)", Exp());
      ulong pm = Raw(111, true, 0.15, 20.0);   // unranked (manual / other) trade, $300 at the stop -> about $420 room left
      double rm = 2500 - Exp(); PrintFormat("room now %.2f", rm);
      bool a3 = Guarded(86080709, 0.25, 20.0, f, w);   // rank 9 wants the full $480-500: only a LOSING lower-ranked trade + an unranked trade left -> shrink, nothing closed
      Check("loser-and-unranked-never-closed", a3 && f < 0.239 && f * 2000 <= rm + 1 && Open(lose) && Open(pm), StringFormat("rank 9 entry, room %.2f: %s %.2f lots (expected shrink below full), loser %s, unranked %s",
            rm, a3 ? "ADMITTED" : "REFUSED " + w, f, Open(lose) ? "open" : "CLOSED", Open(pm) ? "open" : "CLOSED"));
      FTMOPriorityClose = false; double before = Exp();
      bool a4 = Guarded(86080709, 0.25, 20.0, f, w);
      Check("switch-off", MathAbs(Exp() - before - f * 2000) < 1 && Open(lose), StringFormat("priority OFF: %s %.2f lots, nothing closed (loser %s)", a4 ? "ADMITTED" : "REFUSED " + w, f, Open(lose) ? "open" : "CLOSED"));
      Print("HARNESS DONE"); stage = 9;
     }
  }
