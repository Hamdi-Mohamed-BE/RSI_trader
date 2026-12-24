// TEST-ONLY harness (never installed). Firm Profiles 2026-12-24: drives the firm guard (test copy: tester allowed, install + firm inputs as variables)
// through scripted cases for every new firm rule. XAUUSD M1, Mon 2026-11-02 -> Wed 11-04, Model 1, $100k. Prints CHECK <id> PASS/FAIL lines.
#property strict
#include "CalyxComment.mqh"
#include "CalyxFTMOGuard.mqh"
input string HarnessNote = "firm rule checks";
bool done[32]; ulong P[32];
void Check(string id, bool ok, string d) { PrintFormat("CHECK %s %s | %s", id, ok ? "PASS" : "FAIL", d); }
string T(datetime t) { return TimeToString(t, TIME_DATE | TIME_SECONDS); }
void Install(int phase, double initial)
  {
   GlobalVariablesDeleteAll(); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); FTMOPhase = phase; FTMOInitialBalance = initial;
   PrintFormat("INSTALL %s phase %d reference balance %.2f firm size %.2f", T(TimeCurrent()), phase, FTMOReferenceBalance, FTMOInitial());
  }
ulong PosOf(MqlTradeResult &res) { if(res.deal > 0 && HistoryDealSelect(res.deal)) return (ulong)HistoryDealGetInteger(res.deal, DEAL_POSITION_ID); return 0; }
bool Entry(long magic, int dir, MqlTradeResult &res, ulong &pos)
  {
   MqlTradeRequest r = {}; MqlTick t; SymbolInfoTick(_Symbol, t);
   r.action = TRADE_ACTION_DEAL; r.symbol = _Symbol; r.magic = magic; r.volume = 5.0; r.deviation = 50;
   r.type = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL; r.price = dir > 0 ? t.ask : t.bid; r.sl = dir > 0 ? r.price - 20.0 : r.price + 20.0;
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
string StopKey() { return FTMOKey("STOP_" + IntegerToString(FTMODay(TimeGMT()))); }
bool Ledger(double &anchor) { int off = 0, n = 0, l = 0, dd = 0; datetime utc = 0; return FTMOClock(off, utc) && FTMOLedger(anchor, n, l, dd, off, utc); }
void Pulse() { GlobalVariableDel(FTMOKey("POLL")); FTMOPulse(); }
int OnInit() { ArrayInitialize(done, false); FTMOReferenceBalance = AccountInfoDouble(ACCOUNT_BALANCE); FTMOStartUtcTime = (long)TimeGMT(); return INIT_SUCCEEDED; }
void OnTick()
  {
   MqlTradeResult res; ulong p = 0; bool ok;
   // ---------- Monday: static floor, reserve 0 valid, entry / loss caps off, defaults still work
   if(At(0, 1, 9, 0))
     {
      Install(1, 0); FirmFloorStatic = true; FTMO1MaxLossPercent = 10.0; FTMO1DailyReservePercent = 0.0; FirmMaxEntriesPerDay = 0; FirmMaxLossesPerDay = 0; FirmBestDayRule = false;
      Check("static-floor", MathAbs(FTMOHardFloor() - FTMOInitial() * 0.90) < 0.01, StringFormat("floor %.2f = size %.2f x 0.90", FTMOHardFloor(), FTMOInitial()));
      Check("reserve-0-valid", FTMOAllocationValid() && FTMOAllocationBudget() > 0, StringFormat("daily reserve 0 (off): inputs valid, per-trade budget %.2f", FTMOAllocationBudget()));
     }
   if(At(1, 1, 9, 5))
     {
      int n = 0; for(int k = 0; k < 8; k++) { if(Entry(111 + k, k % 2 == 0 ? 1 : -1, res, P[k])) n++; else PrintFormat("entry %d refused: %s", k, res.comment); }
      Check("entry-cap-off-8-entries", n == 8, StringFormat("FirmMaxEntriesPerDay 0: %d of 8 entries accepted (installed guard: 7)", n));
      CloseAllPos();
      ok = Entry(130, 1, res, P[9]); Check("loss-cap-off", ok, StringFormat("after 8 closed trades (%.2f today) the 9th entry: retcode %d %s (installed guard: 3 losses / 7 entries stop the day)", AccountInfoDouble(ACCOUNT_BALANCE) - FTMOReferenceBalance, res.retcode, res.comment));
      CloseAllPos();
      FirmMaxEntriesPerDay = 7; FirmMaxLossesPerDay = 3; ok = Entry(131, 1, res, p);
      Check("caps-on-still-work", !ok && StringFind(res.comment, "entries/losses") >= 0, "caps 7 / 3 back on: entry '" + res.comment + "'");
      FirmMaxEntriesPerDay = 0; FirmMaxLossesPerDay = 0;
     }
   // ---------- Monday: day latch and hard day close
   if(At(2, 1, 12, 0))
     {
      double a = 0; Ledger(a); FirmDayLatchPercent = 0.001;
      ok = Entry(140, 1, res, p);
      Check("day-latch-blocks", !ok && GlobalVariableCheck(StopKey()), StringFormat("equity %.2f vs day anchor %.2f - 0.001%% of size: entry '%s', day stop latched %s", AccountInfoDouble(ACCOUNT_EQUITY), a, res.comment, GlobalVariableCheck(StopKey()) ? "yes" : "no"));
      FirmDayLatchPercent = 0.0; GlobalVariableDel(StopKey()); ok = Entry(141, 1, res, p);
      Check("day-latch-0-off", ok, StringFormat("latch 0 (off): entry retcode %d %s", res.retcode, res.comment));
     }
   if(At(3, 1, 13, 0))
     {
      Entry(142, -1, res, p); int before = PositionsTotal();
      FirmHardDayClosePercent = 0.001; Pulse();
      ok = Entry(143, 1, res, p);
      Check("hard-day-close-all", before >= 2 && PositionsTotal() == 0 && !ok, StringFormat("%d open positions, hard day close at -0.001%%: after the pulse %d open, day stop latched, next entry '%s'", before, PositionsTotal(), res.comment));
      FirmHardDayClosePercent = 0.0; GlobalVariableDel(StopKey());
     }
   // ---------- Tuesday: equity basis
   if(At(4, 2, 10, 0))
     {
      FirmDailyEquityBasis = true; string ek = FTMOKey("EQMID_" + IntegerToString(FTMODay(TimeGMT())));
      GlobalVariableDel(ek); Pulse(); double eq0 = AccountInfoDouble(ACCOUNT_EQUITY);
      Check("eq-basis-pulse-stores-day-equity", GlobalVariableCheck(ek) && MathAbs(GlobalVariableGet(ek) - eq0) < 0.01, StringFormat("first pulse of the day stored equity %.2f (account equity %.2f)", GlobalVariableGet(ek), eq0));
      double a1 = 0; Ledger(a1); GlobalVariableSet(ek, AccountInfoDouble(ACCOUNT_BALANCE) + 500.0); double a2 = 0; Ledger(a2);
      Check("eq-basis-anchor-higher", MathAbs(a2 - (AccountInfoDouble(ACCOUNT_BALANCE) + 500.0)) < 0.01 && MathAbs(a1 - AccountInfoDouble(ACCOUNT_BALANCE)) < 0.01,
            StringFormat("day-start balance %.2f; stored day equity balance+500 -> anchor %.2f (= the higher)", a1, a2));
      FirmDailyEquityBasis = false; double a3 = 0; Ledger(a3);
      Check("eq-basis-off-balance-only", MathAbs(a3 - a1) < 0.01, StringFormat("basis off: anchor %.2f = day-start balance", a3));
      FirmServerDay = true; MqlDateTime s; TimeToStruct(TimeTradeServer(), s); int sd = s.year * 10000 + s.mon * 100 + s.day;
      Check("server-day", FTMODay(TimeGMT()) == sd, StringFormat("server-day mode: guard day %d = server date %d (tester: server time = GMT)", FTMODay(TimeGMT()), sd));
      FirmServerDay = false;
     }
   // ---------- Tuesday: close at target and the min trading days gate
   if(At(5, 2, 11, 0))
     {
      double b = AccountInfoDouble(ACCOUNT_BALANCE); Install(1, b - 2000.0); FirmFloorStatic = true; FTMO1DailyReservePercent = 0.0; FirmMaxEntriesPerDay = 0; FirmMaxLossesPerDay = 0; FirmBestDayRule = false;
      FTMO1TargetPercent = 1.0; FirmCloseAtTarget = true; FirmMinTradingDays = 5;
      ok = Entry(150, 1, res, P[10]); Entry(151, -1, res, P[11]); Pulse();
      Check("min-days-gate-keeps-trading", ok && PositionsTotal() == 2 && !GlobalVariableCheck(FTMOKey("TARGET_" + IntegerToString(FTMOStartUtcTime))),
            StringFormat("equity %.2f >= target %.2f but %d of 5 trading days: still %d open, no target latch", AccountInfoDouble(ACCOUNT_EQUITY), FTMOInitial() * 1.01, firm_trading_days, PositionsTotal()));
      FirmMinTradingDays = 0; Pulse(); ok = Entry(152, 1, res, p);
      Check("close-at-target", PositionsTotal() == 0 && !ok && StringFind(res.comment, "target") >= 0, StringFormat("day rules met: after the pulse %d open, entry '%s'", PositionsTotal(), res.comment));
     }
   // ---------- Wednesday: trading days counted; trailing (installed) floor unchanged
   if(At(6, 3, 10, 0))
     {
      double a = 0; Ledger(a);
      Check("trading-days-counted", firm_trading_days == 1, StringFormat("since the Tuesday 11:00 install: %d trading day(s) (Tuesday), %d profitable day(s)", firm_trading_days, firm_profitable_days));
      FirmFloorStatic = false; Check("trailing-floor-default", MathAbs(FTMOHardFloor() - (FTMO1HighWater() - FTMOInitial() * FTMO1MaxLossPercent / 100.0)) < 0.01, StringFormat("static off: floor %.2f = high water %.2f - 10%% of size", FTMOHardFloor(), FTMO1HighWater()));
      Print("HARNESS DONE");
     }
  }
