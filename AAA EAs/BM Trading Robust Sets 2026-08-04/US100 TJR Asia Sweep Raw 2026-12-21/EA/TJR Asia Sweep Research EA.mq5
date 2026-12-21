// Calyx research: AlgoTradingHub "TJR Asian Session Sweep US100" template (G6, 33021) - RULES.md frozen 2026-12-21. RESEARCH ONLY - never attach to a live chart.
// Asia = the 60 M5 bars before 03:00 NY. London 03:00-07:00 NY: after the Asia low is swept, a bullish structure break (M5 close above the latest confirmed two-candle swing high,
// at least InpMinBars bars after the sweep) -> buy; SL = London low so far, TP = Asia high. Short = mirror. One trade per day. Close 08:00 NY. 1% balance risk.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpAsiaBars = 60;
input int    InpMinBars = 4;
input int    InpReverse = 0;            // owner 2026-12-21 after the MAIN loss: 1 = opposite side, stop / target distances swapped (true mirror); 2 = opposite side, same distances
input bool   InpRandomSide = false;      // control: same signal bars, random direction (SL / TP distances mirrored)
input int    InpSeed = 1;
input double InpRiskPercent = 1.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122106;

CTrade g_trade; datetime g_bar = 0; long g_doneDay = -1; ulong g_seen = 0;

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
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || dist <= 0) return 0.0;
   double perLot = dist / ts * tv, st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathFloor((AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / perLot + 1e-9) / st) * st; v = MathMin(v, mx);
   return (v < mn ? 0.0 : v);
  }
int OnInit()
  {
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(500); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("G6_SPEC asia=%d minbars=%d reverse=%d random=%d seed=%d", InpAsiaBars, InpMinBars, InpReverse, InpRandomSide, InpSeed);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   ulong pt = 0; bool has = OwnPosition(pt);
   if(has)
     {
      if(pt != g_seen) { g_seen = pt; PrintFormat("G6_ENTRY e=%.2f sl=%.2f tp=%.2f", PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL), PositionGetDouble(POSITION_TP)); }
      if(mins >= 480 || (long)(ToNY((datetime)PositionGetInteger(POSITION_TIME)) / 86400) != day) g_trade.PositionClose(pt);
      return;
     }
   datetime b0 = iTime(_Symbol, PERIOD_M5, 0); if(b0 == 0 || b0 == g_bar) return; g_bar = b0;
   if(day == g_doneDay || mins < 185 || mins > 420 || n.day_of_week == 0 || n.day_of_week == 6) return;   // decisions on M5 closes 03:05-07:00 NY
   MqlRates r[]; ArraySetAsSeries(r, true); int cnt = CopyRates(_Symbol, PERIOD_M5, 1, InpAsiaBars + 60, r); if(cnt < InpAsiaBars + 10) return;
   // split: London bars (NY 03:00 .. last closed) and the 60 bars before 03:00 NY
   int nl = 0; while(nl < cnt) { MqlDateTime t; datetime x = ToNY(r[nl].time); TimeToStruct(x, t); if((long)(x / 86400) != day || t.hour * 60 + t.min < 180) break; nl++; }
   if(nl < 1 || nl + InpAsiaBars > cnt) return;
   double ah = -1e18, al = 1e18; for(int i = nl; i < nl + InpAsiaBars; i++) { ah = MathMax(ah, r[i].high); al = MathMin(al, r[i].low); }
   // chronological London arrays: index 0 = 03:00 bar
   double H[], L[], C[]; ArrayResize(H, nl); ArrayResize(L, nl); ArrayResize(C, nl);
   for(int i = 0; i < nl; i++) { H[i] = r[nl - 1 - i].high; L[i] = r[nl - 1 - i].low; C[i] = r[nl - 1 - i].close; }
   int last = nl - 1; int sweepL = -1, sweepH = -1; double lo = 1e18, hi = -1e18;
   for(int i = 0; i <= last; i++) { if(sweepL < 0 && L[i] < al) sweepL = i; if(sweepH < 0 && H[i] > ah) sweepH = i; lo = MathMin(lo, L[i]); hi = MathMax(hi, H[i]); }
   int side = 0; double sl = 0, tp = 0;
   // latest confirmed two-candle swing high / low (2 bars each side) strictly before the last bar
   for(int s = 0; s < 2 && side == 0; s++)
     {
      bool longSide = (s == 0) ? (sweepL >= 0 && (sweepH < 0 || sweepL > sweepH)) : (sweepH >= 0 && (sweepL < 0 || sweepH > sweepL));   // the most recent sweep decides
      if(!longSide && s == 0) continue;
      int sw = (s == 0) ? sweepL : sweepH; if(last - sw < InpMinBars) continue;
      double lvl = 0; bool found = false;
      for(int j = last - 3; j >= 2 && !found; j--)
        {
         if(j + 2 > last - 1) continue;
         if(s == 0 && H[j] > H[j - 1] && H[j] > H[j - 2] && H[j] > H[j + 1] && H[j] > H[j + 2]) { lvl = H[j]; found = true; }
         if(s == 1 && L[j] < L[j - 1] && L[j] < L[j - 2] && L[j] < L[j + 1] && L[j] < L[j + 2]) { lvl = L[j]; found = true; }
        }
      if(!found) continue;
      bool brk = (s == 0) ? (C[last] > lvl && C[last - 1] <= lvl) : (C[last] < lvl && C[last - 1] >= lvl);
      if(!brk) continue;
      side = (s == 0) ? 1 : -1; sl = (s == 0) ? lo : hi; tp = (s == 0) ? ah : al;
     }
   if(side == 0) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double e = side > 0 ? k.ask : k.bid, sd = MathAbs(e - sl), td = (tp - e) * side;
   if(sd <= 0 || td <= 0) { Print("G6_SKIP target or stop already passed"); return; }
   g_doneDay = day;
   if(InpReverse == 1) { side = -side; double t = sd; sd = td; td = t; }
   if(InpReverse == 2) side = -side;
   if(InpRandomSide && MathRand() % 2 == 0) side = -side;
   double v = Lots(sd); if(v <= 0) return; int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = side > 0 ? g_trade.Buy(v, _Symbol, 0, NormalizeDouble(k.ask - sd, dg), NormalizeDouble(k.ask + td, dg), "G6")
                      : g_trade.Sell(v, _Symbol, 0, NormalizeDouble(k.bid + sd, dg), NormalizeDouble(k.bid - td, dg), "G6");
   if(ok) PrintFormat("G6_SIGNAL side=%d asia=%.2f-%.2f stop=%.2f target=%.2f lots=%.2f", side, al, ah, sd, td, v);
  }
