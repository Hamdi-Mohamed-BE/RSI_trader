// TEST-ONLY harness (never installed). 2026-12-24 owner: shrink-to-fit + USTEC 2% symbol cap (fit_rules.py). Drives the real Best 1-Step guard (test copy:
// tester allowed, install inputs -> variables). XAUUSD, $100k, 0.5% per entry. Prints CHECK lines.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "fit check";
bool done = false;
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
bool Raw(long magic, double vol, double sl_pts)
  {
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = ORDER_TYPE_BUY; r.price = t.ask; r.sl = t.ask - sl_pts; r.deviation = 50; r.type_filling = ORDER_FILLING_FOK;
   bool s = OrderSend(r, res); PrintFormat("SETUP buy magic %I64d vol %.2f sl -%.1f -> %s %d", magic, vol, sl_pts, s ? "ok" : "fail", res.retcode); return s;
  }
bool Guarded(long magic, double vol, double sl_pts, double &filled, string &why)
  {
   GlobalVariableDel(FTMOKey("ENTRY_WAIT"));
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = vol;
   r.type = ORDER_TYPE_BUY; r.price = t.ask; r.sl = t.ask - sl_pts; r.deviation = 50;
   bool ok = FTMOOrderSend(r, res) && res.retcode == TRADE_RETCODE_DONE; filled = ok ? res.volume : 0; why = res.comment; return ok;
  }
double Exp(double &same) { double total = 0, reserve = 0; FTMOExposure(_Symbol, total, same, reserve); return total; }
int OnInit() { return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d); if(d.day_of_week != 1 || d.hour < 10 || done) return; done = true;
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0;
   double b = AccountInfoDouble(ACCOUNT_BALANCE), f = 0, s = 0; string w = "";
   Raw(111, 0.60, 20.0);   // another EA: $1,200 at the stop on XAUUSD (0.6 lot x 20 points x 100 oz); gold symbol cap 3 x 0.5% = $1,500 -> $300 room
   PrintFormat("open risk %.2f, symbol %.2f, balance %.2f", Exp(s), s, b);
   FTMOShrinkToFit = false; FTMOSymbolRiskPercent = 0;
   bool a1 = Guarded(201, 0.25, 20.0, f, w);
   Check("shrink-off-refuses", !a1, StringFormat("shrink OFF, $500 entry with $300 room: %s (%s)", a1 ? "ADMITTED" : "REFUSED", w));
   FTMOShrinkToFit = true;
   bool a2 = Guarded(202, 0.25, 20.0, f, w);
   Check("shrink-on-fits-room", a2 && MathAbs(f - 0.15) < 0.011, StringFormat("shrink ON, same entry: %s at %.2f lots (expected 0.15 = $300 room)", a2 ? "ADMITTED" : "REFUSED " + w, f));
   PrintFormat("open risk %.2f, symbol %.2f", Exp(s), s);
   bool a3 = Guarded(203, 0.25, 20.0, f, w);
   Check("symbol-cap-1.5-full", !a3, StringFormat("symbol now $1,500 = 1.5%% cap, shrink ON, no override: %s (%s)", a3 ? "ADMITTED" : "REFUSED", w));
   FTMOSymbolRiskPercent = 2.0;
   bool a4 = Guarded(204, 0.25, 20.0, f, w);
   Check("symbol-override-2pct", a4 && MathAbs(f - 0.25) < 0.011, StringFormat("FTMOSymbolRiskPercent 2.0 -> symbol room $500: %s at %.2f lots (expected full 0.25)", a4 ? "ADMITTED" : "REFUSED " + w, f));
   PrintFormat("open risk %.2f, symbol %.2f", Exp(s), s);
   bool a5 = Guarded(205, 0.25, 20.0, f, w);
   Check("no-room-refused", !a5, StringFormat("symbol now $2,000 = 2%% cap: %s (%s)", a5 ? "ADMITTED" : "REFUSED", w));
   FTMOSymbolRiskPercent = 3.0;   // only the 2.5% total cap binds now: total $2,000 -> $500 room
   Raw(112, 0.20, 20.0);          // +$400 -> total $2,400 -> $100 room = 0.1% of the balance (minimum shrunk size)
   bool a6 = Guarded(206, 0.25, 20.0, f, w);
   Check("total-cap-shrink-min", a6 && MathAbs(f - 0.05) < 0.011, StringFormat("total $2,400 of the 2.5%% cap: %s at %.2f lots (expected 0.05 = $100)", a6 ? "ADMITTED" : "REFUSED " + w, f));
   bool a7 = Guarded(207, 0.25, 20.0, f, w);
   Check("below-min-refused", !a7, StringFormat("total $2,500 = full: %s (%s)", a7 ? "ADMITTED" : "REFUSED", w));
   Print("HARNESS DONE");
  }
