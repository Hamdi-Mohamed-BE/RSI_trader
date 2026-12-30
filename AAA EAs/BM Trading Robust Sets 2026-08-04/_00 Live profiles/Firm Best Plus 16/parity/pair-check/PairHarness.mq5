// TEST-ONLY harness (never installed). 2026-12-30 owner: "make sure pending orders are counted as 1 risk too" + "1.25% on other symbols, only US100 up to 2%".
// Drives the real Best Plus 16 guard (test copy: tester allowed, install inputs -> variables). XAUUSD, prints CHECK lines.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "pending pair check";
bool done = false;
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
bool Raw(ENUM_ORDER_TYPE type, long magic, double vol, double price, double sl)
  {
   MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_PENDING; r.symbol = _Symbol; r.magic = magic; r.volume = vol; r.type = type; r.price = price; r.sl = sl; r.deviation = 50;
   r.type_filling = ORDER_FILLING_FOK; r.type_time = ORDER_TIME_GTC; bool s = OrderSend(r, res); PrintFormat("SETUP magic %I64d type %d vol %.2f price %.2f sl %.2f -> %s %d", magic, type, vol, price, sl, s ? "ok" : "fail", res.retcode); return s;
  }
double Exp(double &same, double &reserve) { double total = 0; FTMOExposure(_Symbol, total, same, reserve); return total; }
bool Near(double a, double b) { return MathAbs(a - b) < 1.0; }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d); if(d.day_of_week != 1 || d.hour < 10 || done) return; done = true;
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0;
   MqlTick t; SymbolInfoTick(_Symbol, t); double s = 0, r = 0;
   // EA 777 pair: buy stop $500 at its stop (0.25 lot x 20 pts x 100 oz), sell stop $300 (0.15 x 20 x 100)
   Raw(ORDER_TYPE_BUY_STOP, 777, 0.25, NormalizeDouble(t.ask + 30.0, _Digits), NormalizeDouble(t.ask + 10.0, _Digits));
   Raw(ORDER_TYPE_SELL_STOP, 777, 0.15, NormalizeDouble(t.bid - 30.0, _Digits), NormalizeDouble(t.bid - 10.0, _Digits));
   FTMOPendingPairOnce = true; double on = Exp(s, r);
   Check("pair-counts-once", Near(on, 500) && Near(s, 500) && Near(r, 500), StringFormat("total %.2f same %.2f reserve %.2f (want 500 = larger side)", on, s, r));
   FTMOPendingPairOnce = false; FTMOOcoPairMagic = 0; FTMOOcoPairMagic2 = 0; double off = Exp(s, r);
   Check("old-rule-sums", Near(off, 800), StringFormat("total %.2f (want 800 = both sides)", off));
   // EA 888: one more buy stop $200 -> its own key, adds to the total
   Raw(ORDER_TYPE_BUY_STOP, 888, 0.10, NormalizeDouble(t.ask + 40.0, _Digits), NormalizeDouble(t.ask + 20.0, _Digits));
   FTMOPendingPairOnce = true; double two = Exp(s, r);
   Check("other-ea-separate", Near(two, 700), StringFormat("total %.2f (want 500 + 200)", two));
   // same EA, second buy stop $100: buy side 500 + 100 = 600 > sell 300 -> 600
   Raw(ORDER_TYPE_BUY_STOP, 777, 0.05, NormalizeDouble(t.ask + 50.0, _Digits), NormalizeDouble(t.ask + 30.0, _Digits));
   double three = Exp(s, r);
   Check("same-side-adds", Near(three, 800), StringFormat("total %.2f (want 600 + 200)", three));
   double cap = FTMOSymbolRiskCap(), bal = AccountInfoDouble(ACCOUNT_BALANCE);
   Check("symbol-cap-1.25", MathAbs(cap - bal * 0.0125) < 0.01, StringFormat("cap %.2f, balance %.2f (want 1.25%% = %.2f)", cap, bal, bal * 0.0125));
   Print("HARNESS DONE");
  }
