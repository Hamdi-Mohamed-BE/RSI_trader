// TEST-ONLY harness (never installed). 2026-12-30 owner "apply all 3 fixes": drives the real rebuilt Best Plus 16 guard (test copy: tester allowed,
// inputs -> variables). XAUUSD, prints CHECK lines. Fix 1 news block on no-check stop orders, fix 2 breach / target latches on them, fix 3 target margin + resume.
#property strict
void CalyxApplyComment(MqlTradeRequest &r) {}
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "ftmo fix check";
bool done = false;
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
bool FreeStop()
  {
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest r = {}; MqlTradeResult res = {};
   r.action = TRADE_ACTION_PENDING; r.symbol = _Symbol; r.magic = 26120301; r.volume = 0.10; r.type = ORDER_TYPE_BUY_STOP;
   r.price = NormalizeDouble(t.ask + 30.0, _Digits); r.sl = NormalizeDouble(t.ask + 10.0, _Digits); r.deviation = 50; r.type_time = ORDER_TIME_GTC;
   bool ok = FTMOOrderSend(r, res); PrintFormat("SEND free stop -> %s retcode %d %s", ok ? "placed" : "refused", res.retcode, res.comment); return ok;
  }
void DeleteOrders() { for(int k = OrdersTotal() - 1; k >= 0; k--) { ulong o = OrderGetTicket(k); MqlTradeRequest q = {}; MqlTradeResult s = {}; q.action = TRADE_ACTION_REMOVE; q.order = o; OrderSend(q, s); } }
void Pulse() { GlobalVariableDel(FTMOKey("POLL")); firm_close_try = 0; FTMOPulse(); }
string TK() { return FTMOKey("TARGET_" + IntegerToString(FTMOStartUtcTime)); }
void OnTick()
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d); if(d.day_of_week != 1 || d.hour < 10 || done) return; done = true;
   GlobalVariablesDeleteAll(); double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   FTMOReferenceBalance = bal; FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = 1; FTMOInitialBalance = 0; FTMOAllowStopOrders = true; FTMOStopOrdersNoChecks = true;
   FirmMinTradingDays = 0; FirmBestDayRule = false; FTMO1TargetPercent = 10.0; FirmCloseAtTarget = true; FirmTargetMarginPercent = 0.1; InpCalyxNewsBlock = true;
   // fix 1
   GlobalVariableSet("CNB_" + _Symbol, (double)(TimeCurrent() + 600)); bool a = FreeStop(); Check("news-blocks-free-stop", !a, "free stop during a news block must be refused");
   GlobalVariableDel("CNB_" + _Symbol); bool b = FreeStop(); Check("free-stop-ok-without-news", b && OrdersTotal() == 1, StringFormat("placed %d, orders %d", b, OrdersTotal())); DeleteOrders();
   // fix 2
   GlobalVariableSet(TK(), 1); bool c = FreeStop(); Check("target-latch-blocks-free-stop", !c, "after close-at-target"); GlobalVariableDel(TK());
   string bk = FTMOKey("BREACHED_" + IntegerToString(FTMOStartUtcTime)); GlobalVariableSet(bk, 1); bool e = FreeStop(); Check("breach-latch-blocks-free-stop", !e, "account breached"); GlobalVariableDel(bk);
   FTMOInitialBalance = bal / 1.2; bool f = FreeStop(); Check("target-met-blocks-free-stop", !f, "balance >= target (initial set to balance / 1.2)"); FTMOInitialBalance = 0; DeleteOrders();
   // fix 3: open a position without the guard, then move the initial capital so equity sits between target and target + margin, then above it
   MqlTick t; SymbolInfoTick(_Symbol, t); MqlTradeRequest q = {}; MqlTradeResult s = {}; q.action = TRADE_ACTION_DEAL; q.symbol = _Symbol; q.volume = 0.10; q.type = ORDER_TYPE_BUY;
   q.price = t.ask; q.sl = NormalizeDouble(t.ask - 20.0, _Digits); q.deviation = 50; q.magic = 999; OrderSend(q, s); double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   FTMOInitialBalance = eq / 1.1005; Pulse(); Check("no-close-below-margin", PositionsTotal() == 1 && !GlobalVariableCheck(TK()), StringFormat("equity +10.05%%: positions %d latch %d", PositionsTotal(), GlobalVariableCheck(TK())));
   FTMOInitialBalance = AccountInfoDouble(ACCOUNT_EQUITY) / 1.102; Pulse(); Check("close-above-margin", PositionsTotal() == 0 && GlobalVariableCheck(TK()), StringFormat("equity +10.2%%: positions %d latch %d", PositionsTotal(), GlobalVariableCheck(TK())));
   double b2 = AccountInfoDouble(ACCOUNT_BALANCE); FTMOInitialBalance = b2 / 1.05; Pulse(); Check("resume-if-below-target", !GlobalVariableCheck(TK()), StringFormat("closed balance only +5%% of initial: latch %d (want removed)", GlobalVariableCheck(TK())));
   FTMOInitialBalance = b2 / 1.12; GlobalVariableSet(TK(), 1); Pulse(); Check("keep-latch-above-target", GlobalVariableCheck(TK()), StringFormat("closed balance +12%%: latch %d (want kept)", GlobalVariableCheck(TK())));
   Print("HARNESS DONE");
  }
