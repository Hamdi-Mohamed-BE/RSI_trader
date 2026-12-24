// Calyx research: AlgoTradingHub "Turnaround Tuesday DE40" template (G10, 33023) - RULES.md frozen 2026-12-21. RESEARCH ONLY - never attach to a live chart.
// Entry weekday (New York date, default Monday) 02:05-15:55 NY: buy at market the first time the bid is below the D1 SMA(40) of completed daily closes.
// Fixed notional (default $10,000), no stop, no target. Exit: the first tick at or after 15:55 NY on the following weekday (default Tuesday). One trade per entry day.
#property version "1.10"
// v1.10 (2026-12-22, Turnaround Tuesday Stop 2026-12-22/RULES.md): optional protective stop InpStopATR x D1 ATR(14) of completed days below the entry. 0 = v1.00 (no stop).
#property strict
#include <Trade/Trade.mqh>

input int    InpEntryWeekday = 1;          // NY weekday of the entry (1 = Monday ... 4 = Thursday)
input bool   InpUseSMA = true;             // false = control: buy at the window start, no SMA condition
input int    InpSMAPeriod = 40;
input int    InpStartMinute = 125;         // 02:05 NY
input int    InpEndMinute = 955;           // 15:55 NY (last entry minute)
input int    InpExitMinute = 955;          // 15:55 NY on the exit day
input double InpNotionalUSD = 10000.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122110;
input double InpStopATR = 0.0;           // 0 = no stop (v1.00); k = stop at entry - k x D1 ATR(14)
input int    InpATRPeriod = 14;

CTrade g_trade; int g_sma = INVALID_HANDLE; int g_atr = INVALID_HANDLE; long g_doneDay = -1; long g_entryDay = -1; ulong g_seen = 0;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
datetime ToNY(const datetime server)
  {
   datetime utc = server - InpServerUtcOffsetHours * 3600; MqlDateTime p; TimeToStruct(utc, p);
   datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6);
   return utc + (utc >= a && utc < b ? -4 : -5) * 3600;
  }
bool OwnPosition(ulong &t)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong k = PositionGetTicket(i); if(k > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { t = k; return true; } }
   return false;
  }
double Lots(const double price)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || price <= 0) return 0.0;
   double perLot = price / ts * tv;   // account-currency value of 1 lot
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathFloor((InpNotionalUSD / perLot + 1e-9) / st) * st; v = MathMin(v, mx);
   return (v < mn ? 0.0 : v);
  }
int OnInit()
  {
   g_sma = iMA(_Symbol, PERIOD_D1, InpSMAPeriod, 0, MODE_SMA, PRICE_CLOSE); if(g_sma == INVALID_HANDLE) return INIT_FAILED;
   if(InpStopATR > 0) { g_atr = iATR(_Symbol, PERIOD_D1, InpATRPeriod); if(g_atr == INVALID_HANDLE) return INIT_FAILED; }
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("TT_SPEC weekday=%d sma=%d period=%d start=%d end=%d exit=%d notional=%.0f stopATR=%.2f", InpEntryWeekday, InpUseSMA, InpSMAPeriod, InpStartMinute, InpEndMinute, InpExitMinute, InpNotionalUSD, InpStopATR);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   ulong pt = 0; bool has = OwnPosition(pt);
   if(has)
     {
      if(pt != g_seen) { g_seen = pt; PrintFormat("TT_ENTRY e=%.2f", PositionGetDouble(POSITION_PRICE_OPEN)); }
      long exitDay = g_entryDay + 1;   // next calendar day (Mon -> Tue ... Thu -> Fri); a holiday moves the exit to the first tick after it
      if(g_entryDay < 0 || day > exitDay || (day == exitDay && mins >= InpExitMinute)) g_trade.PositionClose(pt);
      return;
     }
   if(n.day_of_week != InpEntryWeekday || day == g_doneDay || mins < InpStartMinute || mins > InpEndMinute) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   if(InpUseSMA)
     {
      double s[1]; if(CopyBuffer(g_sma, 0, 1, 1, s) != 1) return;   // SMA of the last 40 COMPLETED daily closes (no repaint)
      if(k.bid >= s[0]) return;
     }
   double v = Lots(k.ask); if(v <= 0) { g_doneDay = day; return; }
   double sl = 0.0;
   if(InpStopATR > 0)
     {
      double a[1]; if(CopyBuffer(g_atr, 0, 1, 1, a) != 1 || a[0] <= 0) return;   // ATR of the last completed daily bars
      double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); sl = MathFloor((k.ask - InpStopATR * a[0]) / ts) * ts;
     }
   if(g_trade.Buy(v, _Symbol, 0, sl, 0, "TT")) { g_doneDay = day; g_entryDay = day; PrintFormat("TT_BUY day=%d bid=%.2f lots=%.2f", n.day_of_week, k.bid, v); }
  }
