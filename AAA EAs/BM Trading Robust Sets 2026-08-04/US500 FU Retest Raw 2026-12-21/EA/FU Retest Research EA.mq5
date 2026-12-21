// Calyx research: AlgoTradingHub "4H FU Retest US500" template (G5, 33031) - RULES.md frozen 2026-12-21. RESEARCH ONLY - never attach to a live chart.
// Asia range = M15 bars 02:00-05:59 NY. Window 06:00-09:59 NY: low < Asia low and its last close (09:45 bar) > Asia high -> long setup; high > Asia high and last close < Asia low -> short.
// 10:00-14:00 NY: enter at market on the first touch of the 06:00-09:59 range midpoint. SL 4 x ATR(14, M15), TP 0.5 x SL. One trade per day. No time exit. 1% balance risk.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpStopATR = 4.0;
input double InpTPofSL = 0.5;
input bool   InpRandomSide = false;      // control: same setup days and touch, random direction
input bool   InpNoSweep = false;         // control: setup from the 06-10 close vs the Asia range only (no sweep needed)
input int    InpSeed = 1;
input double InpRiskPercent = 1.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122105;

CTrade g_trade; int g_atr = INVALID_HANDLE; long g_day = -1; int g_side = 0; double g_mid = 0; bool g_done = false; ulong g_seen = 0;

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
// Builds today's setup at 10:00 NY from M15 bars: returns side (+1 / -1 / 0) and midpoint
int Setup(const long nyDay, double &mid)
  {
   MqlRates r[]; ArraySetAsSeries(r, true); int n = CopyRates(_Symbol, PERIOD_M15, 0, 200, r); if(n < 60) return 0;
   double ah = -1e18, al = 1e18, wh = -1e18, wl = 1e18, wc = 0; datetime wct = 0; int na = 0, nw = 0;
   for(int i = 0; i < n; i++)
     {
      datetime ny = ToNY(r[i].time); if((long)(ny / 86400) != nyDay) continue;
      MqlDateTime t; TimeToStruct(ny, t); int m = t.hour * 60 + t.min;
      if(m >= 120 && m < 360) { ah = MathMax(ah, r[i].high); al = MathMin(al, r[i].low); na++; }
      if(m >= 360 && m < 600) { wh = MathMax(wh, r[i].high); wl = MathMin(wl, r[i].low); nw++; if(r[i].time > wct) { wct = r[i].time; wc = r[i].close; } }
     }
   if(na < 8 || nw < 8) return 0;
   mid = (wh + wl) / 2.0;
   bool L = wc > ah && (InpNoSweep || wl < al), S = wc < al && (InpNoSweep || wh > ah);
   PrintFormat("G5_SETUP asia=%.2f-%.2f win=%.2f-%.2f close=%.2f long=%d short=%d", al, ah, wl, wh, wc, L, S);
   return L ? 1 : (S ? -1 : 0);
  }
int OnInit()
  {
   g_atr = iATR(_Symbol, PERIOD_M15, 14); if(g_atr == INVALID_HANDLE) return INIT_FAILED;
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(500); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("G5_SPEC stopatr=%.2f tp=%.2f random=%d nosweep=%d seed=%d", InpStopATR, InpTPofSL, InpRandomSide, InpNoSweep, InpSeed);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   ulong pt = 0; bool has = OwnPosition(pt);
   if(has && pt != g_seen) { g_seen = pt; PrintFormat("G5_ENTRY e=%.2f sl=%.2f tp=%.2f", PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL), PositionGetDouble(POSITION_TP)); }
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   if(day != g_day) { g_day = day; g_side = 0; g_done = false; g_mid = 0; }
   if(g_done || mins < 600 || mins >= 840 || n.day_of_week == 0 || n.day_of_week == 6) return;
   if(g_side == 0 && g_mid == 0) { g_mid = -1; g_side = Setup(day, g_mid); if(g_side == 0) { g_done = true; return; } }
   if(has) return;                                     // one position at a time (no time exit: an older trade can still be open)
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   bool touch = g_side > 0 ? k.bid <= g_mid : k.ask >= g_mid;
   if(!touch) return;
   g_done = true;
   int side = g_side; if(InpRandomSide) side = (MathRand() % 2 == 0 ? 1 : -1);
   double a[1]; if(CopyBuffer(g_atr, 0, 1, 1, a) != 1) return;
   double sd = InpStopATR * a[0], td = InpTPofSL * sd, v = Lots(sd); if(v <= 0) return; int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = side > 0 ? g_trade.Buy(v, _Symbol, 0, NormalizeDouble(k.ask - sd, dg), NormalizeDouble(k.ask + td, dg), "G5")
                      : g_trade.Sell(v, _Symbol, 0, NormalizeDouble(k.bid + sd, dg), NormalizeDouble(k.bid - td, dg), "G5");
   if(ok) PrintFormat("G5_SIGNAL side=%d mid=%.2f atr=%.2f lots=%.2f", side, g_mid, a[0], v);
  }
