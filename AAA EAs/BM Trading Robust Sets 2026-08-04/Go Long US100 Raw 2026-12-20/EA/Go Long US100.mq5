// Calyx research: AlgoTradingHub "Go Long US100" template rules (RULES.md, frozen 2026-12-20). RESEARCH ONLY. Never attach to a live chart.
// 11:05-15:30 NY: buy at market when the M1 bar two back made a new server-day high (day from 17:00 NY); $10k notional, no SL / TP; close 15:30 NY.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpNotional = 10000.0;
input int    InpServerUtcOffsetHours = 0;   // Exness = UTC
input int    InpFirstMinute = 665;          // 11:05 NY
input int    InpLastMinute = 930;           // 15:30 NY (no entries from here; close here)
input int    InpDayStartMode = 0;           // 0 = server day from 17:00 NY (template), 1 = from 09:30 NY (RTHHIGH)
input int    InpMode = 0;                   // 0 = new-high signal, 1 = random minute each day (control), 2 = every day at the first minute
input int    InpSeed = 1;
input long   InpMagic = 26122002;

CTrade g_trade;
datetime g_lastBar = 0;
long g_dayKey = -1; double g_runHigh = 0.0;
long g_randDay = -1; int g_randMin = -1;
long g_tradedDay = -1;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int NyOffset(const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc, p);
   datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6);
   return (utc >= a && utc < b ? -4 : -5);
  }
datetime ToNy(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + NyOffset(utc) * 3600; }
int NyMinute(const datetime ny) { MqlDateTime s; TimeToStruct(ny, s); return s.hour * 60 + s.min; }
long DayKey(const datetime ny) { return (long)((ny + (InpDayStartMode == 0 ? 7 * 3600 : -(9 * 3600 + 30 * 60))) / 86400); }   // template server day = NY + 7 h
long NyDate(const datetime ny) { return (long)(ny / 86400); }

bool OwnPosition(ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { ticket = t; return true; }
     }
   return false;
  }

double Lots(double price)
  {
   double one = 0.0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, price, price * 1.01, one) || one <= 0.0) return 0.0;   // value of a 1% move for 1 lot
   double raw = InpNotional * 0.01 / one;
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double v = MathFloor((MathMin(raw, mx) + 1e-9) / st) * st;
   return (v < mn ? 0.0 : v);
  }

int OnInit()
  {
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(500); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("GL_SPEC notional=%.0f first=%d last=%d daystart=%d mode=%d seed=%d", InpNotional, InpFirstMinute, InpLastMinute, InpDayStartMode, InpMode, InpSeed);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime now = TimeCurrent(); datetime ny = ToNy(now); int mins = NyMinute(ny);
   ulong t;
   bool has = OwnPosition(t);
   if(has && (mins >= InpLastMinute || mins < InpFirstMinute)) { if(!g_trade.PositionClose(t)) Print("GL close failed: ", g_trade.ResultRetcodeDescription()); return; }
   datetime b0 = iTime(_Symbol, PERIOD_M1, 0); if(b0 <= 0 || b0 == g_lastBar) return; g_lastBar = b0;
   // day-high bookkeeping on the bar two back (template lag)
   datetime t2 = iTime(_Symbol, PERIOD_M1, 2); double h2 = iHigh(_Symbol, PERIOD_M1, 2);
   if(t2 <= 0 || h2 <= 0) return;
   long k2 = DayKey(ToNy(t2));
   bool signal = false;
   if(k2 != g_dayKey) { g_dayKey = k2; g_runHigh = h2; }
   else { signal = (g_runHigh > 0 && h2 > g_runHigh); g_runHigh = MathMax(g_runHigh, h2); }
   int bm = NyMinute(ToNy(b0));
   if(bm < InpFirstMinute || bm >= InpLastMinute || has) return;
   long nd = NyDate(ToNy(b0));
   if(nd == g_tradedDay) return;            // one trade a day (the template closes only at 15:30)
   bool go = false;
   if(InpMode == 0) go = signal;
   else if(InpMode == 1)
     {
      if(nd != g_randDay) { g_randDay = nd; g_randMin = InpFirstMinute + (int)(MathRand() % (InpLastMinute - InpFirstMinute)); }
      go = (bm >= g_randMin);
     }
   else go = true;
   if(!go) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double v = Lots(k.ask); if(v <= 0) { Print("GL skip: below minimum lot"); return; }
   if(g_trade.Buy(v, _Symbol, 0, 0, 0, "GL")) { g_tradedDay = nd; PrintFormat("GL_ENTRY e=%.2f v=%.2f mode=%d", k.ask, v, InpMode); }
   else Print("GL order rejected: ", g_trade.ResultRetcodeDescription());
  }
