// Calyx research: AlgoTradingHub "Friday Range Monday Short US100" template (G4, 33022) - RULES.md frozen 2026-12-21. RESEARCH ONLY - never attach to a live chart.
// Monday 09:30 NY: if Thursday and Friday were normal full RTH sessions (09:30-16:00 NY), Friday's RTH high <= Thursday's RTH high and Monday's open is inside Friday's
// RTH range -> sell at market. SL = entry + 0.1 x D1 ATR(14), TP = entry - 1.0 x ATR; skip if the stop distance > 50 points. Flat 16:00 NY. 1% balance risk.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpStopATR = 0.1;
input double InpTargetATR = 1.0;
input double InpMaxStopPts = 50.0;
input int    InpEntryWeekday = 1;        // NY weekday of the entry (1 = Monday); the two prior trading days are checked
input bool   InpUseFilter = true;        // false = control: sell every entry day at 09:30, same stop / target
input bool   InpRandomSide = false;      // control: same signal days, random direction (stop / target mirrored)
input int    InpSeed = 1;
input double InpRiskPercent = 1.0;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122104;

CTrade g_trade; int g_atr = INVALID_HANDLE; long g_doneDay = -1; ulong g_seen = 0;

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
// RTH stats of the last two NY trading days before nyDay: day index (NY days), high, low, first / last RTH minute
bool PriorSessions(const long nyDay, double &h1, double &l1, double &h2, double &l2, bool &normal)
  {
   MqlRates r[]; ArraySetAsSeries(r, true); int n = CopyRates(_Symbol, PERIOD_M1, 0, 9000, r); if(n < 1000) return false;
   long days[2] = {-1, -1}; double hh[2] = {-1e18, -1e18}, ll[2] = {1e18, 1e18}; int lastm[2] = {0, 0}, firstm[2] = {9999, 9999}; int found = 0;
   for(int i = 0; i < n; i++)
     {
      datetime ny = ToNY(r[i].time); long d = (long)(ny / 86400); if(d >= nyDay) continue;
      MqlDateTime t; TimeToStruct(ny, t); if(t.day_of_week == 0 || t.day_of_week == 6) continue;
      int m = t.hour * 60 + t.min; if(m < 570 || m >= 960) continue;      // RTH 09:30-15:59 bar opens
      int k = -1;
      if(found > 0 && days[found - 1] == d) k = found - 1;
      else { if(found == 2) break; days[found] = d; k = found; found++; }
      hh[k] = MathMax(hh[k], r[i].high); ll[k] = MathMin(ll[k], r[i].low); lastm[k] = MathMax(lastm[k], m); firstm[k] = MathMin(firstm[k], m);
     }
   if(found < 2) return false;
   // k = 0 is the most recent session (Friday), k = 1 the one before (Thursday)
   normal = (days[0] == nyDay - 3 && days[1] == nyDay - 4) && lastm[0] >= 955 && lastm[1] >= 955 && firstm[0] <= 575 && firstm[1] <= 575;
   if(InpEntryWeekday != 1) normal = (lastm[0] >= 955 && lastm[1] >= 955 && firstm[0] <= 575 && firstm[1] <= 575);
   h1 = hh[0]; l1 = ll[0]; h2 = hh[1]; l2 = ll[1]; return true;
  }
int OnInit()
  {
   g_atr = iATR(_Symbol, PERIOD_D1, 14); if(g_atr == INVALID_HANDLE) return INIT_FAILED;
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(500); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("G4_SPEC stop=%.2f target=%.2f max=%.1f weekday=%d filter=%d random=%d seed=%d", InpStopATR, InpTargetATR, InpMaxStopPts, InpEntryWeekday, InpUseFilter, InpRandomSide, InpSeed);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   datetime ny = ToNY(TimeCurrent()); MqlDateTime n; TimeToStruct(ny, n); long day = (long)(ny / 86400); int mins = n.hour * 60 + n.min;
   ulong pt = 0; bool has = OwnPosition(pt);
   if(has)
     {
      if(pt != g_seen) { g_seen = pt; PrintFormat("G4_ENTRY e=%.2f sl=%.2f tp=%.2f", PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL), PositionGetDouble(POSITION_TP)); }
      if(mins >= 960 || day != g_doneDay) g_trade.PositionClose(pt);
      return;
     }
   if(n.day_of_week != InpEntryWeekday || day == g_doneDay || mins < 570 || mins >= 575) return;   // first tick of 09:30-09:34 NY
   g_doneDay = day;
   double h1, l1, h2, l2; bool normal = false; if(!PriorSessions(day, h1, l1, h2, l2, normal)) { Print("G4_SKIP no sessions"); return; }
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double open = k.bid;
   if(InpUseFilter && !(normal && h1 <= h2 && open >= l1 && open <= h1)) return;
   double a[1]; if(CopyBuffer(g_atr, 0, 1, 1, a) != 1) return;
   double sd = InpStopATR * a[0], td = InpTargetATR * a[0];
   if(sd > InpMaxStopPts) { PrintFormat("G4_SKIP stop %.1f > max", sd); return; }
   int side = -1; if(InpRandomSide) side = (MathRand() % 2 == 0 ? 1 : -1);
   double v = Lots(sd); if(v <= 0) return; int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = side < 0 ? g_trade.Sell(v, _Symbol, 0, NormalizeDouble(k.bid + sd, dg), NormalizeDouble(k.bid - td, dg), "G4")
                      : g_trade.Buy(v, _Symbol, 0, NormalizeDouble(k.ask - sd, dg), NormalizeDouble(k.ask + td, dg), "G4");
   if(ok) PrintFormat("G4_SIGNAL side=%d open=%.2f friH=%.2f friL=%.2f thuH=%.2f atr=%.1f lots=%.2f", side, open, h1, l1, h2, a[0], v);
  }
