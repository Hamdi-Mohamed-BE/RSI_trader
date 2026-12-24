// Calyx research: Instagram reel patternexit DhTR-aCRvpr (2026-12-23) "S&P 500 only at night" - RULES.md frozen 2026-12-24. RESEARCH ONLY - never attach to a live chart.
// Mode 0 NIGHT (the reel): every weekday buy at the first tick at/after 16:00 NY, sell at the first tick at/after 09:30 NY on the next trading day (Friday -> Monday).
// Mode 1 DAY (the reel's comparison): buy at 09:30 NY, sell at 16:00 NY the same day. Fixed notional, no stop / target.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>
input int    InpMode = 0;                  // 0 = night (buy close, sell open), 1 = day (buy open, sell close)
input int    InpCloseMinute = 960;         // 16:00 NY
input int    InpOpenMinute = 570;          // 09:30 NY
input double InpNotionalUSD = 10000.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122401;
CTrade g_trade; long g_doneDay = -1, g_entryDay = -1;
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
   double perLot = price / ts * tv, st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathMin(MathFloor((InpNotionalUSD / perLot + 1e-9) / st) * st, mx); return (v < mn ? 0.0 : v);
  }
int OnInit() { g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol); PrintFormat("SPN_SPEC mode=%d", InpMode); return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   bool wk = n.day_of_week >= 1 && n.day_of_week <= 5; ulong pt = 0;
   int entryMin = InpMode == 0 ? InpCloseMinute : InpOpenMinute, exitMin = InpMode == 0 ? InpOpenMinute : InpCloseMinute;
   if(OwnPosition(pt))
     {
      bool go = InpMode == 0 ? (wk && day > g_entryDay && mins >= exitMin) : (day > g_entryDay || mins >= exitMin);
      if(go) g_trade.PositionClose(pt);
      return;
     }
   if(!wk || day == g_doneDay || mins < entryMin || mins >= entryMin + 30) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double v = Lots(k.ask); if(v <= 0) { g_doneDay = day; return; }
   if(g_trade.Buy(v, _Symbol, 0, 0, 0, InpMode == 0 ? "NIGHT" : "DAY")) { g_doneDay = day; g_entryDay = day; }
  }
