// TEST-ONLY harness (never installed). 2026-12-24 owner: "count [the Gold Breakout buy + sell stop pair] as 1 not 2".
// Drives the real Best 1-Step guard (test copy: tester allowed, install inputs -> variables). Prints CHECK lines.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}   // TEST-ONLY: the package wrapper defines the comment label
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "oco pair check";
bool done[8];
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
bool Raw(ENUM_TRADE_REQUEST_ACTIONS a, ENUM_ORDER_TYPE type, long magic, double vol, double price, double sl)   // NOT through the guard: sets up the account state
  {
   MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = a; r.symbol = _Symbol; r.magic = magic; r.volume = vol; r.type = type; r.price = price; r.sl = sl; r.deviation = 50;
   r.type_filling = ORDER_FILLING_FOK; if(a == TRADE_ACTION_PENDING) r.type_time = ORDER_TIME_GTC;
   bool s = OrderSend(r, res); PrintFormat("SETUP %s magic %I64d type %d vol %.2f price %.2f sl %.2f -> %s %d", EnumToString(a), magic, type, vol, price, sl, s ? "ok" : "fail", res.retcode); return s;
  }
double Exp(double &same, double &reserve) { double total = 0; FTMOExposure(_Symbol, total, same, reserve); return total; }
int OnInit() { ArrayInitialize(done, false); return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d); if(d.day_of_week != 1 || d.hour < 10 || done[0]) return; done[0] = true;
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0;
   MqlTick t; SymbolInfoTick(_Symbol, t); double b = AccountInfoDouble(ACCOUNT_BALANCE);
   // 1 open position of another EA, $400 at the stop (0.2 lot x 20 points x 100 oz); all on XAUUSD -> the per-symbol cap (3 x 0.5% = 1.5%) is the binding one
   for(int i = 0; i < 1; i++) Raw(TRADE_ACTION_DEAL, ORDER_TYPE_BUY, 111 + i, 0.20, t.ask, t.ask - 20.0);
   // Gold Breakout pair: buy stop + sell stop, each $500 at the stop
   Raw(TRADE_ACTION_PENDING, ORDER_TYPE_BUY_STOP, 26120301, 0.25, NormalizeDouble(t.ask + 30.0, _Digits), NormalizeDouble(t.ask + 10.0, _Digits));
   Raw(TRADE_ACTION_PENDING, ORDER_TYPE_SELL_STOP, 26120301, 0.25, NormalizeDouble(t.bid - 30.0, _Digits), NormalizeDouble(t.bid - 10.0, _Digits));
   double s1, r1, s0, r0; FTMOOcoPairMagic = 26120301; double new_total = Exp(s1, r1); FTMOOcoPairMagic = 0; double old_total = Exp(s0, r0);
   Check("exposure-pair-once", MathAbs(new_total - 900) < 15 && MathAbs(old_total - 1400) < 15,
         StringFormat("1 open trade $400 + Gold Breakout buy stop $500 + sell stop $500: total at the stops NEW %.2f (pair once) vs OLD %.2f (sum); symbol %.2f vs %.2f; reserve %.2f vs %.2f", new_total, old_total, s1, s0, r1, r0));
   // other pending orders still sum
   Raw(TRADE_ACTION_PENDING, ORDER_TYPE_BUY_STOP, 999, 0.25, NormalizeDouble(t.ask + 40.0, _Digits), NormalizeDouble(t.ask + 20.0, _Digits));
   FTMOOcoPairMagic = 26120301; double with_other = Exp(s1, r1);
   Check("exposure-other-pending-sums", MathAbs(with_other - 1400) < 15, StringFormat("+ a buy stop of another EA ($500): total %.2f (= 900 + 500)", with_other));
   // delete it again, then a new $500 XAUUSD entry of another EA: 400 + 500 + 500 = 1,400 <= 1,500 gold cap (NEW) vs 400 + 1,000 + 500 = 1,900 > 1,500 (OLD)
   for(int k = OrdersTotal() - 1; k >= 0; k--) { ulong o = OrderGetTicket(k); if(o > 0 && OrderGetInteger(ORDER_MAGIC) == 999) { MqlTradeRequest q = {}; MqlTradeResult x = {}; q.action = TRADE_ACTION_REMOVE; q.order = o; if(!OrderSend(q, x)) Print("remove failed"); } }
   SymbolInfoTick(_Symbol, t);
   MqlTradeRequest r = {}; MqlTradeResult res = {}; r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = 222; r.volume = 0.25; r.type = ORDER_TYPE_SELL; r.price = t.bid; r.sl = t.bid + 20.0; r.deviation = 50;
   FTMOOcoPairMagic = 0; bool old_ok = FTMOOrderSend(r, res); int old_rc = (int)res.retcode; string old_c = res.comment;
   if(old_ok && res.retcode == TRADE_RETCODE_DONE) { PrintFormat("OLD rule admitted the entry (unexpected), closing it"); }
   ZeroMemory(res); SymbolInfoTick(_Symbol, t); r.price = t.bid; r.sl = t.bid + 20.0; r.magic = 223;
   FTMOOcoPairMagic = 26120301; bool new_ok = FTMOOrderSend(r, res);
   Check("entry-old-blocked-new-allowed", !(old_ok && old_rc == TRADE_RETCODE_DONE) && new_ok && res.retcode == TRADE_RETCODE_DONE,
         StringFormat("balance %.2f, total cap 2.5%% = %.2f, gold cap 1.5%%; new $500 sell entry: OLD rule %s (%d %s), NEW rule %s (%d %s)", b, b * 0.025, old_ok && old_rc == TRADE_RETCODE_DONE ? "ADMITTED" : "BLOCKED", old_rc, old_c,
                     new_ok && res.retcode == TRADE_RETCODE_DONE ? "ADMITTED" : "BLOCKED", res.retcode, res.comment));
   Print("HARNESS DONE");
  }
