// TEST-ONLY harness (never installed). CoTrader audit 2026-12-14: drives the real Best 1-Step guard (test copy: tester allowed,
// install inputs turned into variables so a reinstall can be simulated) through scripted cases. Prints CHECK <id> PASS/FAIL lines.
#property strict
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "audit step checks";
bool done[32]; ulong P[16]; double bal0 = 0, fundedB = 0;
void Budget(string id)
  {
   double b = AccountInfoDouble(ACCOUNT_BALANCE), want = b * 0.005, old = MathMin(FTMOReferenceBalance, AccountInfoDouble(ACCOUNT_EQUITY)) * 0.005;
   Check(id, MathAbs(FTMOAllocationBudget() - want) < 0.01, StringFormat("balance %.2f, install balance %.2f: guard per-trade budget %.2f = 0.5%% of the current balance %.2f (old rule min(install balance, equity) x 0.5%% = %.2f)", b, FTMOReferenceBalance, FTMOAllocationBudget(), want, old));
  }
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
string T(datetime t) { return TimeToString(t, TIME_DATE | TIME_SECONDS); }
void Install(int phase, double initial)
  {
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = phase; FTMOInitialBalance = initial;
   PrintFormat("INSTALL %s phase %d reference balance %.2f firm size %.2f", T(TimeCurrent()), phase, FTMOReferenceBalance, FTMOInitial());
  }
ulong PosOf(MqlTradeResult &res) { if(res.deal > 0 && HistoryDealSelect(res.deal)) return (ulong)HistoryDealGetInteger(res.deal, DEAL_POSITION_ID); return 0; }
bool Entry(long magic, int dir, MqlTradeResult &res, ulong &pos, bool badtp = false)
  {
   MqlTradeRequest r = {}; MqlTick t; SymbolInfoTick(_Symbol, t);
   r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = 5.0; r.deviation = 50;
   r.type = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL; r.price = dir > 0 ? t.ask : t.bid; r.sl = dir > 0 ? r.price - 20.0 : r.price + 20.0;
   if(badtp) r.tp = dir > 0 ? r.price - 5.0 : r.price + 5.0;
   ZeroMemory(res); bool s = FTMOOrderSend(r, res); pos = PosOf(res);
   return s && (res.retcode == TRADE_RETCODE_DONE || res.retcode == TRADE_RETCODE_DONE_PARTIAL);
  }
bool ClosePos(ulong ticket, MqlTradeResult &res)
  {
   ZeroMemory(res); if(!PositionSelectByTicket(ticket)) return false;
   MqlTradeRequest r = {}; MqlTick t; SymbolInfoTick(_Symbol, t); bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
   r.action = TRADE_ACTION_DEAL; r.position = ticket; r.symbol = _Symbol; r.volume = PositionGetDouble(POSITION_VOLUME); r.type = buy ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   r.price = buy ? t.bid : t.ask; r.deviation = 50; r.magic = PositionGetInteger(POSITION_MAGIC);
   bool s = FTMOOrderSend(r, res); return s && res.retcode == TRADE_RETCODE_DONE;
  }
void CloseAllPos() { MqlTradeResult x; for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong t = PositionGetTicket(i); if(t > 0) ClosePos(t, x); } }
bool At(int idx, int dow, int hh, int mm)
  {
   if(done[idx]) return false; MqlDateTime d; TimeToStruct(TimeCurrent(), d);
   if(d.day_of_week != dow || d.hour * 60 + d.min < hh * 60 + mm) return false; done[idx] = true; return true;
  }
int Lock() { return FileOpen(FTMOIdentity() + ".lock", FILE_READ | FILE_WRITE | FILE_BIN | FILE_COMMON); }
string ReqKey() { return FTMOKey("REQ_" + IntegerToString(FTMODay(TimeGMT()))); }
int OnInit() { ArrayInitialize(done, false); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlTradeResult res; ulong p = 0; bool ok;
   // ---------------- Monday: H1 mid-day reinstall, H4 / H5 lock, H4 request budget
   if(At(0, 1, 9, 0)) { bal0 = AccountInfoDouble(ACCOUNT_BALANCE); Install(1, 0); }
   if(At(1, 1, 10, 0)) { ok = Entry(111, 1, res, P[1]); Check("setup-entry", ok, StringFormat("%s retcode %d %s", T(TimeCurrent()), res.retcode, res.comment)); }
   if(At(2, 1, 10, 30)) { ok = ClosePos(P[1], res); PrintFormat("closed first trade at %s, today P&L %.2f", T(TimeCurrent()), AccountInfoDouble(ACCOUNT_BALANCE) - bal0); }
   if(At(3, 1, 11, 0))
     {
      double now_bal = AccountInfoDouble(ACCOUNT_BALANCE); Install(1, 0);   // mid-day reinstall on the same day
      int off = 0, n = 0, l = 0, dd = 0; datetime utc = 0; double anchor = 0; bool led = FTMOClock(off, utc) && FTMOLedger(anchor, n, l, dd, off, utc);
      Check("H1-midday-reinstall-anchor", led && MathAbs(anchor - bal0) < 0.01 && MathAbs(now_bal - bal0) > 0.01,
            StringFormat("Prague-midnight balance %.2f; balance at reinstall %.2f (today P&L %.2f); guard daily anchor %.2f (old guard used the reinstall balance %.2f); daily hard-loss line %.2f vs old %.2f",
                         bal0, now_bal, now_bal - bal0, anchor, now_bal, anchor - FTMODailyHardLoss(), now_bal - FTMODailyHardLoss()));
     }
   if(At(4, 1, 12, 0))
     {
      ok = Entry(111, 1, res, P[2]); int h = Lock();
      Check("lock-held-by-test", h != INVALID_HANDLE && ok, "harness holds the shared guard lock (another EA busy)");
      datetime t0 = TimeLocal(); ok = Entry(222, -1, res, p); long e1 = (long)(TimeLocal() - t0);   // guard clock: in the tester Sleep() moves simulated time
      Check("H5-entry-retries-lock-12s", !ok && StringFind(res.comment, "busy") >= 0 && e1 >= 11 && e1 <= 13, StringFormat("entry with the lock held: refused '%s' after %I64d s of retries on the guard clock (old guard: refused at once)", res.comment, e1));
      t0 = TimeLocal(); ok = ClosePos(P[2], res); long e2 = (long)(TimeLocal() - t0);
      Check("H4-close-with-lock-held", ok && e2 <= 2, StringFormat("close with the lock held: retcode %d after %I64d s on the guard clock (1.5 s lock wait, then closes without it; old guard: refused 'portfolio busy')", res.retcode, e2));
      FileClose(h);
     }
   if(At(5, 1, 12, 30))
     {
      ok = Entry(111, 1, res, P[3]); GlobalVariableSet(ReqKey(), 5000);
      ok = Entry(222, 1, res, p); Check("H4-budget-blocks-entries", !ok && StringFind(res.comment, "request budget") >= 0, "request counter 5,000: entry '" + res.comment + "'");
      ok = ClosePos(P[3], res); Check("H4-budget-never-blocks-close", ok, StringFormat("request counter 5,000: close retcode %d %s (old guard: refused)", res.retcode, res.comment));
      GlobalVariableDel(ReqKey());
     }
   // ---------------- Tuesday: H7 uncertain latch, H5 reconciliation wait and per-EA wait
   if(At(6, 2, 10, 0))
     {
      ok = Entry(111, 1, res, P[4]);
      FTMOLatch(FTMOKey("UNCERTAIN"), "test: simulated uncertain execution of magic 111"); GlobalVariableSet(FTMOKey("UNCERTAIN_AT"), (double)TimeLocal() - 31); GlobalVariableSet(FTMOKey("UNCERTAIN_MAGIC"), 111);
      ok = Entry(222, 1, res, p); Check("H7-latch-blocks-entries", !ok && StringFind(res.comment, "latched") >= 0, "entry while UNCERTAIN: '" + res.comment + "'");
      GlobalVariableDel(FTMOKey("POLL")); FTMOPulse();
      Check("H7-uncertain-auto-resolves", !GlobalVariableCheck(FTMOKey("UNCERTAIN")), "after 30 s the pulse reconciled positions/orders and cleared the latch");
      ok = Entry(222, 1, res, P[5]); Check("H7-entries-resume", ok, StringFormat("entry after resolution: retcode %d %s", res.retcode, res.comment));
      CloseAllPos();
     }
   if(At(7, 2, 11, 0))
     {
      GlobalVariableSet(FTMOKey("ENTRY_WAIT"), (double)TimeLocal() + 3); datetime tl0 = TimeLocal(); uint t0 = GetTickCount();
      ok = Entry(111, 1, res, P[6]);
      Check("H5-waits-out-reconciliation", ok, StringFormat("entry 3 s after another EA's fill: retcode %d '%s', guard clock %s -> %s, %u ms (old guard: refused at once)", res.retcode, res.comment, T(tl0), T(TimeLocal()), GetTickCount() - t0));
      CloseAllPos();
     }
   if(At(8, 3, 10, 0))   // Wednesday morning: Tuesday already used the 3-losses cap (run 1)
     {
      ok = Entry(111, 1, res, p, true); Check("forced-failed-entry", !ok, StringFormat("magic 111 entry with an invalid TP: retcode %d", res.retcode));
      ok = Entry(111, 1, res, p); Check("H5-same-EA-waits-5s", !ok && StringFind(res.comment, "this EA") >= 0, "same EA right after its failure: '" + res.comment + "'");
      ok = Entry(222, 1, res, P[7]); Check("H5-other-EA-not-blocked", ok, StringFormat("another EA right after the failure: retcode %d %s (old guard: every EA blocked 60 s)", res.retcode, res.comment));
      CloseAllPos();
     }
   // ---------------- Wednesday: 15:55 time exit with the lock held and the request budget used up
   if(At(9, 3, 15, 50)) { ok = Entry(111, 1, res, P[8]); Check("setup-1550", ok, StringFormat("%s retcode %d", T(TimeCurrent()), res.retcode)); }
   if(At(10, 3, 15, 55))
     {
      int h = Lock(); GlobalVariableSet(ReqKey(), 5000); datetime c0 = TimeCurrent();
      ok = ClosePos(P[8], res); datetime ct = 0; if(res.deal > 0 && HistoryDealSelect(res.deal)) ct = (datetime)HistoryDealGetInteger(res.deal, DEAL_TIME);
      Check("H4-1555-flat-on-time", ok && ct >= c0 && ct - c0 < 60, StringFormat("15:55 close with the lock held AND the request budget used up: closed at %s", T(ct)));
      FileClose(h); GlobalVariableDel(ReqKey());
     }
   // ---------------- Thursday: H3 deposit in the challenge
   if(At(11, 4, 10, 0))
     {
      Install(1, 0); bool dep = TesterDeposit(1000.0);
      ok = Entry(111, 1, res, p);
      Budget("CURBAL-budget-grows-with-balance");
      Check("H3-deposit-stops-entries", dep && !ok && StringFind(res.comment, "baseline") >= 0, "after a 1,000 deposit: entry '" + res.comment + "' (alert line above)");
     }
   // ---------------- Friday: H3 funded reward withdrawal (accepted) and a withdrawal below the account size (refused)
   if(At(12, 5, 9, 0)) { fundedB = AccountInfoDouble(ACCOUNT_BALANCE); Install(3, fundedB - 2000.0); }
   if(At(13, 5, 10, 0))
     {
      bool w = TesterWithdrawal(1000.0); Budget("CURBAL-budget-shrinks-with-balance"); ok = Entry(111, 1, res, P[9]);
      Check("H3-reward-accepted", w && ok && MathAbs(FTMO1HighWater() - (fundedB - 1000.0)) < 0.01,
            StringFormat("funded, balance %.2f, size %.2f: withdrew 1,000 -> entry retcode %d, trailing high-water re-based to %.2f", fundedB, FTMOInitial(), res.retcode, FTMO1HighWater()));
      CloseAllPos();
     }
   if(At(14, 5, 11, 0))
     {
      bool w = TesterWithdrawal(2000.0); ok = Entry(222, 1, res, p);
      Check("H3-withdrawal-below-size-refused", w && !ok, StringFormat("withdrew 2,000 more -> balance %.2f below size %.2f: entry '%s'", AccountInfoDouble(ACCOUNT_BALANCE), FTMOInitial(), res.comment));
      Print("HARNESS DONE");
     }
  }
