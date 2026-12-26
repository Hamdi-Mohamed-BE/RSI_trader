// Calyx research 2026-12-25: copy of USDJPY Range Breakouts (2026-12-20) for the Alpha Unpacked 'USDJPY London lunch box' (RULES.md of USDJPY London Lunch Box Raw 2026-12-25).
// Added: InpClock 2 = London (EU DST), InpRangeShift (2 = old behaviour), InpOCO (false = both stops stay, a stop-out can fill the other side). Defaults = original EA.
// Original header: AlgoTradingHub USDJPY range-breakout templates G7 / G8 (RULES.md, frozen 2026-12-20).
// RESEARCH ONLY. Never attach to a live chart. Range of N bars one bar back; at a clock time place buy stop at the high / sell stop at the low (SL other side,
// no TP); one fill deletes the other; exit / delete after a fixed holding time (= the template's clock exit).
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpClock = 0;                       // 0 = New York (US DST), 1 = Bucharest (EU DST), 2 = London (EU DST)
input ENUM_TIMEFRAMES InpRangeTF = PERIOD_M1;    // evaluation / range timeframe
input int    InpRangeBars = 180;
input int    InpPlaceMinute = 1380;              // clock minute of day of the evaluation (bar-open time of the new bar): G7 NY 23:00, G8 Bucharest 06:00
input int    InpHoldMinutes = 720;               // G7 23:00 -> 11:00 NY; G8 06:00 -> 21:00 Bucharest = 900
input bool   InpOneTradePerDay = false;          // G8: no trade yet that clock day
input double InpRiskPercent = 1.0;
input int    InpServerUtcOffsetHours = 0;
input bool   InpRandomHour = false;              // control: place at a random clock hour each day (same minute offset), same holding time
input int    InpSeed = 1;
input long   InpMagic = 26122007;
input int    InpRangeShift = 2;                  // first bar of the range (1 = the bar that just closed)
input bool   InpOCO = true;                      // true = a fill deletes the other stop

CTrade g_trade;
datetime g_lastBar = 0, g_placed = 0;
long g_randDay = -1; int g_randMin = -1; long g_tradeDay = -1;
ulong g_seen = 0;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int LastSunday(const int y, const int m) { int d = NthSunday(y, m, 4); return (d + 7 <= (m == 3 || m == 10 ? 31 : 30) ? d + 7 : d); }
int ClockOffset(const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc, p);
   if(InpClock == 0)
     { datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return (utc >= a && utc < b ? -4 : -5); }
   datetime a = MakeUtc(p.year, 3, LastSunday(p.year, 3), 1), b = MakeUtc(p.year, 10, LastSunday(p.year, 10), 1); return (utc >= a && utc < b ? 3 : 2) - (InpClock == 2 ? 2 : 0);
  }
datetime ToClock(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + ClockOffset(utc) * 3600; }
datetime ToNy(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; MqlDateTime p; TimeToStruct(utc, p);
   datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return utc + (utc >= a && utc < b ? -4 : -5) * 3600; }
int MinuteOf(const datetime t) { MqlDateTime s; TimeToStruct(t, s); return s.hour * 60 + s.min; }

bool OwnPosition(ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { ticket = t; return true; }
     }
   return false;
  }
int OwnPendings()
  {
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--) { ulong t = OrderGetTicket(i); if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic) n++; }
   return n;
  }
void DeletePendings()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     { ulong t = OrderGetTicket(i); if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic) g_trade.OrderDelete(t); }
  }

double Lots(ENUM_ORDER_TYPE type, double entry, double stop)
  {
   double one = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, stop, one) || MathAbs(one) <= 0.0) return 0.0;
   double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / MathAbs(one);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double v = MathFloor((MathMin(raw, mx) + 1e-9) / st) * st;
   return (v < mn ? 0.0 : v);
  }

int OnInit()
  {
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(50); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("UJ_SPEC clock=%d tf=%d bars=%d place=%d hold=%d oneday=%d risk=%.2f random=%d seed=%d", InpClock, InpRangeTF, InpRangeBars, InpPlaceMinute, InpHoldMinutes,
               InpOneTradePerDay, InpRiskPercent, InpRandomHour, InpSeed);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime now = TimeCurrent();
   ulong pt; bool has = OwnPosition(pt);
   if(has && pt != g_seen) { g_seen = pt; PrintFormat("UJ_ENTRY e=%.3f sl=%.3f", PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL)); g_tradeDay = (long)(ToClock(now) / 86400); }
   if(has && InpOCO) DeletePendings();                           // one side filled: delete the other
   if(g_placed > 0 && now >= g_placed + InpHoldMinutes * 60)     // template clock exit
     {
      DeletePendings();
      if(has && !g_trade.PositionClose(pt)) return;              // retry next tick (market closed etc.)
      if(!OwnPosition(pt) && OwnPendings() == 0) g_placed = 0;
      return;
     }
   datetime b0 = iTime(_Symbol, InpRangeTF, 0); if(b0 <= 0 || b0 == g_lastBar) return; g_lastBar = b0;
   datetime ck = ToClock(b0); int cm = MinuteOf(ck); long cd = (long)(ck / 86400);
   int want = InpPlaceMinute;
   if(InpRandomHour)
     {
      if(cd != g_randDay) { g_randDay = cd; g_randMin = (int)(MathRand() % 24) * 60 + (InpPlaceMinute % 60); }
      want = g_randMin;
      // control only: never hold into the weekend (template windows never do)
      datetime ny = ToNy(b0 + InpHoldMinutes * 60); MqlDateTime w; TimeToStruct(ny, w);
      if(w.day_of_week == 6 || w.day_of_week == 0 || (w.day_of_week == 5 && MinuteOf(ny) >= 16 * 60 + 45)) return;
     }
   if(cm != want || has || OwnPendings() > 0 || g_placed > 0) return;
   if(InpOneTradePerDay && g_tradeDay == cd) return;
   int hi = iHighest(_Symbol, InpRangeTF, MODE_HIGH, InpRangeBars, InpRangeShift), lo = iLowest(_Symbol, InpRangeTF, MODE_LOW, InpRangeBars, InpRangeShift);
   if(hi < 0 || lo < 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double H = NormalizeDouble(iHigh(_Symbol, InpRangeTF, hi), dg), L = NormalizeDouble(iLow(_Symbol, InpRangeTF, lo), dg);
   if(H <= L) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point; bool any = false;
   if(H > k.ask + lvl) { double v = Lots(ORDER_TYPE_BUY, H, L); if(v > 0 && g_trade.BuyStop(v, H, _Symbol, L, 0, ORDER_TIME_GTC, 0, "UJ")) any = true; }
   if(L < k.bid - lvl) { double v = Lots(ORDER_TYPE_SELL, L, H); if(v > 0 && g_trade.SellStop(v, L, _Symbol, H, 0, ORDER_TIME_GTC, 0, "UJ")) any = true; }
   if(any) { g_placed = b0; PrintFormat("UJ_PLACE H=%.3f L=%.3f clock=%02d:%02d", H, L, cm / 60, cm % 60); }
  }
