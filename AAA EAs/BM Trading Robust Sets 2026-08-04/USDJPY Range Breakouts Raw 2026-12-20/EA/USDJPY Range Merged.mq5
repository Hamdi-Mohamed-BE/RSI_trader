// Calyx research: G7 + G8 USDJPY range breakouts merged into ONE EA (owner 2026-12-20). RESEARCH ONLY - never attach to a live chart.
// Two independent slots with the frozen RULES.md rules of the separate research EA (USDJPY Range Breakouts.mq5):
//   slot 0 = G7: New York clock, 180 M1 bars one bar back, stops at NY 23:00, out after 720 min (NY 11:00)
//   slot 1 = G8: Bucharest clock, 6 H1 bars one bar back, stops at 06:00, out after 900 min (21:00), one trade per Bucharest day
// Each slot: buy stop at the range high (SL range low) + sell stop at the range low (SL range high), no target, first fill deletes the slot's other stop.
// Slots use their own magic (InpMagic, InpMagic + 1) and never touch each other's orders. Risk per slot = InpRiskPercent x InpSlotRiskFactor of the balance.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpRiskPercent = 0.5;               // per-EA risk % of balance
input double InpSlotRiskFactor = 0.5;            // each slot risks this share (0.5 = the merged EA risks one EA's worth when both trade)
input bool   InpEnableG7 = true;
input bool   InpEnableG8 = true;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122007;

struct Slot { int clock; ENUM_TIMEFRAMES tf; int bars; int place; int hold; bool oneDay; long magic; datetime lastBar; datetime placed; long tradeDay; ulong seen; string tag; string cmt; };
Slot S[2];
CTrade g_trade;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int LastSunday(const int y, const int m) { int d = NthSunday(y, m, 4); return (d + 7 <= (m == 3 || m == 10 ? 31 : 30) ? d + 7 : d); }
int ClockOffset(const int clock, const datetime utc)
  {
   MqlDateTime p; TimeToStruct(utc, p);
   if(clock == 0)
     { datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return (utc >= a && utc < b ? -4 : -5); }
   datetime a = MakeUtc(p.year, 3, LastSunday(p.year, 3), 1), b = MakeUtc(p.year, 10, LastSunday(p.year, 10), 1); return (utc >= a && utc < b ? 3 : 2);
  }
datetime ToClock(const int clock, const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + ClockOffset(clock, utc) * 3600; }
int MinuteOf(const datetime t) { MqlDateTime s; TimeToStruct(t, s); return s.hour * 60 + s.min; }

bool OwnPosition(const long magic, ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == magic) { ticket = t; return true; }
     }
   return false;
  }
int OwnPendings(const long magic)
  {
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--) { ulong t = OrderGetTicket(i); if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == magic) n++; }
   return n;
  }
void DeletePendings(const long magic)
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     { ulong t = OrderGetTicket(i); if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == magic) g_trade.OrderDelete(t); }
  }

double Lots(ENUM_ORDER_TYPE type, double entry, double stop)
  {
   double one = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, stop, one) || MathAbs(one) <= 0.0) return 0.0;
   double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent * InpSlotRiskFactor / 100.0 / MathAbs(one);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double v = MathFloor((MathMin(raw, mx) + 1e-9) / st) * st;
   return (v < mn ? 0.0 : v);
  }

void Init(Slot &s, int clock, ENUM_TIMEFRAMES tf, int bars, int place, int hold, bool oneDay, long magic, string tag)
  { s.clock = clock; s.tf = tf; s.bars = bars; s.place = place; s.hold = hold; s.oneDay = oneDay; s.magic = magic; s.lastBar = 0; s.placed = 0; s.tradeDay = -1; s.seen = 0; s.tag = tag; s.cmt = (tag == "G7" ? "USDJPY Breakout NYC" : "USDJPY Breakout Daily"); }

int OnInit()
  {
   Init(S[0], 0, PERIOD_M1, 180, 1380, 720, false, InpMagic, "G7");
   Init(S[1], 1, PERIOD_H1, 6, 360, 900, true, InpMagic + 1, "G8");
   g_trade.SetDeviationInPoints(50); g_trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("UJM_SPEC risk=%.2f slotfactor=%.2f g7=%d g8=%d", InpRiskPercent, InpSlotRiskFactor, InpEnableG7, InpEnableG8);
   return INIT_SUCCEEDED;
  }

void Step(Slot &s)
  {
   g_trade.SetExpertMagicNumber((ulong)s.magic);
   datetime now = TimeCurrent();
   ulong pt; bool has = OwnPosition(s.magic, pt);
   if(has && pt != s.seen) { s.seen = pt; PrintFormat("UJM_ENTRY %s e=%.3f sl=%.3f", s.tag, PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL)); s.tradeDay = (long)(ToClock(s.clock, now) / 86400); }
   if(has) DeletePendings(s.magic);
   if(s.placed > 0 && now >= s.placed + s.hold * 60)
     {
      DeletePendings(s.magic);
      if(has && !g_trade.PositionClose(pt)) return;
      if(!OwnPosition(s.magic, pt) && OwnPendings(s.magic) == 0) s.placed = 0;
      return;
     }
   datetime b0 = iTime(_Symbol, s.tf, 0); if(b0 <= 0 || b0 == s.lastBar) return; s.lastBar = b0;
   datetime ck = ToClock(s.clock, b0); int cm = MinuteOf(ck); long cd = (long)(ck / 86400);
   if(cm != s.place || has || OwnPendings(s.magic) > 0 || s.placed > 0) return;
   if(s.oneDay && s.tradeDay == cd) return;
   int hi = iHighest(_Symbol, s.tf, MODE_HIGH, s.bars, 2), lo = iLowest(_Symbol, s.tf, MODE_LOW, s.bars, 2);
   if(hi < 0 || lo < 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double H = NormalizeDouble(iHigh(_Symbol, s.tf, hi), dg), L = NormalizeDouble(iLow(_Symbol, s.tf, lo), dg);
   if(H <= L) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point; bool any = false;
   if(H > k.ask + lvl) { double v = Lots(ORDER_TYPE_BUY, H, L); if(v > 0 && g_trade.BuyStop(v, H, _Symbol, L, 0, ORDER_TIME_GTC, 0, s.cmt)) any = true; }
   if(L < k.bid - lvl) { double v = Lots(ORDER_TYPE_SELL, L, H); if(v > 0 && g_trade.SellStop(v, L, _Symbol, H, 0, ORDER_TIME_GTC, 0, s.cmt)) any = true; }
   if(any) { s.placed = b0; PrintFormat("UJM_PLACE %s H=%.3f L=%.3f clock=%02d:%02d", s.tag, H, L, cm / 60, cm % 60); }
  }

void OnTick()
  {
   if(InpEnableG7) Step(S[0]);
   if(InpEnableG8) Step(S[1]);
  }
