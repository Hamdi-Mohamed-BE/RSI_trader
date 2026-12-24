// Calyx research: edgeful "$NQ ORB breakeven" (London) raw test - RULES.md frozen 2026-12-22 (IB EA + breakeven move; London 10-min ORB defaults). RESEARCH ONLY - never attach to a live chart.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpIBStartMin = 180;           // 03:00 NY
input int    InpIBEndMin = 190;             // 03:10 NY (range = bars before this minute)
input int    InpCutoffMin = 660;            // 11:00 NY: delete unfilled orders (no entry cutoff on the card)
input int    InpFlatMin = 660;              // 11:00 NY: close the position
input double InpEntryFrac = 0.0;          // entry beyond the IB edge, x IB
input double InpStopFrac = 1.0;           // stop from the entry, x IB
input double InpTargetFrac = 0.275;         // target from the entry, x IB
input double InpRiskPercent = 1.0;
input double InpBEFrac = 0.475;             // move the stop to the entry after this fraction of the way to the target (0 = off)
input int    InpSideMode = 0;               // 0 both, 1 long only, 2 short only, 3 random side per day (control)
input int    InpSeed = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122211;

CTrade g_trade; long g_day = -1; bool g_placed = false; bool g_done = false;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int NYOffset(const datetime utc) { MqlDateTime p; TimeToStruct(utc, p); datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return (utc >= a && utc < b ? -4 : -5); }
datetime ToNY(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + NYOffset(utc) * 3600; }

bool HasPosition(ulong &t) { for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong k = PositionGetTicket(i); if(k > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { t = k; return true; } } return false; }
int DeleteOrders() { int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) { ulong k = OrderGetTicket(i); if(k > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic) { g_trade.OrderDelete(k); n++; } } return n; }
int OrdersCount() { int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) { ulong k = OrderGetTicket(i); if(k > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic) n++; } return n; }
double Lots(const double dist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || dist <= 0) return 0.0;
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0, perLot = dist / ts * tv;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathFloor((risk / perLot + 1e-9) / st) * st; v = MathMin(v, mx); return (v < mn ? 0.0 : v);
  }
int OnInit() { g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(50); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed); PrintFormat("EIB_SPEC entry=%.3f stop=%.3f target=%.3f side=%d", InpEntryFrac, InpStopFrac, InpTargetFrac, InpSideMode); return INIT_SUCCEEDED; }

void OnTick()
  {
   datetime srv = TimeCurrent(); datetime ny = ToNY(srv); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   if(day != g_day) { g_day = day; g_placed = false; g_done = false; }
   ulong pt = 0; bool has = HasPosition(pt);
   if(has)
     {
      if(OrdersCount() > 0) DeleteOrders();
      if(mins >= InpFlatMin) { g_trade.PositionClose(pt); return; }
      if(InpBEFrac > 0 && PositionSelectByTicket(pt))
        {
         double op = PositionGetDouble(POSITION_PRICE_OPEN), tp = PositionGetDouble(POSITION_TP), sl = PositionGetDouble(POSITION_SL); MqlTick q;
         if(tp > 0 && SymbolInfoTick(_Symbol, q))
           {
            bool lng = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
            if(lng && sl < op && q.bid >= op + InpBEFrac * (tp - op)) g_trade.PositionModify(pt, op, tp);
            if(!lng && (sl > op || sl == 0) && q.ask <= op - InpBEFrac * (op - tp)) g_trade.PositionModify(pt, op, tp);
           }
        }
      return;
     }
   if(g_placed && OrdersCount() == 0) g_done = true;   // filled and closed, or deleted
   if(mins >= InpCutoffMin) { if(OrdersCount() > 0) DeleteOrders(); return; }
   if(g_placed || g_done || n.day_of_week == 0 || n.day_of_week == 6 || mins < InpIBEndMin) return;
   // IB from M1 bars 03:00-03:59 NY of today
   datetime nyStart = ny - (mins - InpIBStartMin) * 60 - n.sec, nyEnd = ny - (mins - InpIBEndMin) * 60 - n.sec;
   int off = (int)(srv - ny);   // server minus NY seconds
   MqlRates r[]; int c = CopyRates(_Symbol, PERIOD_M1, nyStart + off, nyEnd + off - 1, r);
   g_placed = true;
   if(c < (InpIBEndMin - InpIBStartMin) * 8 / 10) { PrintFormat("EIB_SKIP bars=%d", c); return; }
   double hi = r[0].high, lo = r[0].low; for(int i = 1; i < c; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   double ib = hi - lo; if(ib <= 0) return;
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   int side = InpSideMode; if(side == 3) side = (MathRand() % 2 == 0 ? 1 : 2);
   double bl = MathCeil((hi + InpEntryFrac * ib) / ts) * ts, sl_ = MathFloor((lo - InpEntryFrac * ib) / ts) * ts, d = InpStopFrac * ib, tp = InpTargetFrac * ib;
   double v = Lots(d); if(v <= 0) { PrintFormat("EIB_SKIP lots ib=%.1f", ib); return; }
   if(side != 2 && k.ask < bl) g_trade.BuyStop(v, bl, _Symbol, NormalizeDouble(bl - d, _Digits), NormalizeDouble(bl + tp, _Digits), ORDER_TIME_GTC, 0, "EIB");
   if(side != 1 && k.bid > sl_) g_trade.SellStop(v, sl_, _Symbol, NormalizeDouble(sl_ + d, _Digits), NormalizeDouble(sl_ - tp, _Digits), ORDER_TIME_GTC, 0, "EIB");
   PrintFormat("EIB_IB hi=%.1f lo=%.1f ib=%.1f bars=%d buy=%.1f sell=%.1f lots=%.2f", hi, lo, ib, c, bl, sl_, v);
  }
