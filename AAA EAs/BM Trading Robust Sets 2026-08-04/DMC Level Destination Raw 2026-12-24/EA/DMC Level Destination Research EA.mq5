// Calyx research: DMC level destination - OUR version of the "Stop Trading Support And Resistance Like This" level ranking (RULES.md frozen 2026-12-24). RESEARCH ONLY.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>
input int    InpLookbackDays = 250;
input int    InpPivotSide = 2;
input int    InpEMAPeriod = 50;
input int    InpATRPeriod = 14;
input double InpTieATR = 0.25;
input double InpMinATR = 0.5;
input double InpMaxATR = 3.0;
input int    InpEntryMinute = 570;        // 09:30 NY
input int    InpFlatMinute = 955;         // 15:55 NY
input double InpRiskPercent = 1.0;
input int    InpDirMode = 0;              // 0 = trend (rule), 1 = random direction control (same target logic on the chosen side)
input int    InpSeed = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122402;
CTrade g_trade; int g_ema = INVALID_HANDLE, g_atr = INVALID_HANDLE; long g_doneDay = -1;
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
double Lots(const double dist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || dist <= 0) return 0.0;
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0, perLot = dist / ts * tv;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathMin(MathFloor((risk / perLot + 1e-9) / st) * st, mx); return (v < mn ? 0.0 : v);
  }
int OnInit()
  {
   g_ema = iMA(_Symbol, PERIOD_D1, InpEMAPeriod, 0, MODE_EMA, PRICE_CLOSE); g_atr = iATR(_Symbol, PERIOD_D1, InpATRPeriod);
   if(g_ema == INVALID_HANDLE || g_atr == INVALID_HANDLE) return INIT_FAILED;
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("DMCL_SPEC lookback=%d side=%d ema=%d atr=%d dir=%d", InpLookbackDays, InpPivotSide, InpEMAPeriod, InpATRPeriod, InpDirMode); return INIT_SUCCEEDED;
  }
// best untested level in direction dir (+1 above / -1 below) from price px; returns 0 if none
double Target(const int dir, const double px, const double atr, int &passes)
  {
   MqlRates r[]; ArraySetAsSeries(r, true); int n = CopyRates(_Symbol, PERIOD_D1, 0, InpLookbackDays + 1, r); if(n < 20) return 0.0;
   double best1 = 0, best2 = 0; int p1 = 0, p2 = 0; double d1 = DBL_MAX, d2 = DBL_MAX;
   for(int i = InpPivotSide + 1; i < n - InpPivotSide; i++)   // r[0] = today (partial), completed bars from 1; pivot needs 2 completed bars after it
     {
      double bh = MathMax(r[i].open, r[i].close), bl = MathMin(r[i].open, r[i].close); bool isR = true, isS = true;
      for(int k = 1; k <= InpPivotSide; k++)
        {
         if(MathMax(r[i - k].open, r[i - k].close) >= bh || MathMax(r[i + k].open, r[i + k].close) >= bh) isR = false;
         if(MathMin(r[i - k].open, r[i - k].close) <= bl || MathMin(r[i + k].open, r[i + k].close) <= bl) isS = false;
        }
      double L = 0;
      if(dir > 0 && isR && bh > px) L = bh;
      if(dir < 0 && isS && bl < px) L = bl;
      if(L == 0) continue;
      bool tested = false;
      for(int j = i - 1; j >= 0 && !tested; j--) { if(dir > 0 ? r[j].high >= L : r[j].low <= L) tested = true; }
      if(tested) continue;
      int pt = 0; for(int j = 1; j < n; j++) { double lo = MathMin(r[j].open, r[j].close), hi = MathMax(r[j].open, r[j].close); if(lo < L && L < hi) pt++; }
      double d = MathAbs(L - px);
      if(d < d1) { best2 = best1; d2 = d1; p2 = p1; best1 = L; d1 = d; p1 = pt; }
      else if(d < d2) { best2 = L; d2 = d; p2 = pt; }
     }
   if(best1 == 0) return 0.0;
   if(best2 != 0 && d2 - d1 <= InpTieATR * atr && p2 < p1) { passes = p2; return best2; }
   passes = p1; return best1;
  }
void OnTick()
  {
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min; ulong pt = 0;
   if(OwnPosition(pt)) { if(mins >= InpFlatMinute || mins < InpEntryMinute) g_trade.PositionClose(pt); return; }
   if(n.day_of_week < 1 || n.day_of_week > 5 || day == g_doneDay || mins < InpEntryMinute || mins >= InpEntryMinute + 30) return;
   g_doneDay = day;
   double e[1], a[1]; MqlRates y[]; ArraySetAsSeries(y, true);
   if(CopyBuffer(g_ema, 0, 1, 1, e) != 1 || CopyBuffer(g_atr, 0, 1, 1, a) != 1 || CopyRates(_Symbol, PERIOD_D1, 1, 1, y) != 1) return;
   int dir = y[0].close > e[0] ? 1 : -1; if(InpDirMode == 1) dir = (MathRand() % 2 == 0) ? 1 : -1;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double px = dir > 0 ? k.ask : k.bid; int passes = 0; double L = Target(dir, px, a[0], passes); if(L == 0) { PrintFormat("DMCL_SKIP nolevel dir=%d", dir); return; }
   double dist = MathAbs(L - px); if(dist < InpMinATR * a[0] || dist > InpMaxATR * a[0]) { PrintFormat("DMCL_SKIP dist=%.2f atr=%.2f", dist, a[0]); return; }
   double v = Lots(dist); if(v <= 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS); double sl = NormalizeDouble(dir > 0 ? px - dist : px + dist, dg), tp = NormalizeDouble(L, dg);
   bool ok = dir > 0 ? g_trade.Buy(v, _Symbol, 0, sl, tp, "DMCL") : g_trade.Sell(v, _Symbol, 0, sl, tp, "DMCL");
   if(ok) PrintFormat("DMCL_ENTRY dir=%d px=%.2f level=%.2f dist=%.2f atr=%.2f passes=%d", dir, px, L, dist, a[0], passes);
  }
