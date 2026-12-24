// Calyx research: edgeful "$NQ engulfing candle" (Asia) raw test - RULES.md frozen 2026-12-22. RESEARCH ONLY - never attach to a live chart.
#property version "1.10"
// v1.10 (2026-12-22, owner question "invert the rules?"): InpSideMode 4 = exact mirror (fade the engulfing; target = 1.40 x size, stop = 0.825 x size). Default path unchanged.
#property strict
#include <Trade/Trade.mqh>

input int    InpFirstBarMin = 1140;         // 19:00 NY: first engulfing bar open
input int    InpLastBarMin = 210;           // 03:30 NY: last engulfing bar open (next day)
input int    InpFlatMin = 240;              // 04:00 NY: close the position
input double InpMaxRangePct = 1.25;         // engulfing range <= this % of its close
input double InpTargetMult = 0.825;
input double InpStopMult = 1.40;
input double InpRiskPercent = 1.0;
input int    InpSideMode = 0;               // 0 = engulfing direction, 3 = random side (control), 4 = mirror (fade)
input int    InpSeed = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122207;

CTrade g_trade; datetime g_bar = 0;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int NYOffset(const datetime utc) { MqlDateTime p; TimeToStruct(utc, p); datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return (utc >= a && utc < b ? -4 : -5); }
datetime ToNY(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + NYOffset(utc) * 3600; }
int NYMin(const datetime server) { MqlDateTime n; TimeToStruct(ToNY(server), n); return n.hour * 60 + n.min; }
bool HasPosition(ulong &t) { for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong k = PositionGetTicket(i); if(k > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { t = k; return true; } } return false; }
double Lots(const double dist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || dist <= 0) return 0.0;
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0, perLot = dist / ts * tv;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathFloor((risk / perLot + 1e-9) / st) * st; v = MathMin(v, mx); return (v < mn ? 0.0 : v);
  }
bool InWindow(const int m) { return (m >= InpFirstBarMin || m <= InpLastBarMin); }
int OnInit() { g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(50); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed); PrintFormat("EEN_SPEC max=%.2f tp=%.3f sl=%.3f side=%d", InpMaxRangePct, InpTargetMult, InpStopMult, InpSideMode); return INIT_SUCCEEDED; }

void OnTick()
  {
   int m = NYMin(TimeCurrent()); ulong pt = 0; bool has = HasPosition(pt);
   if(has && m >= InpFlatMin && m < InpFirstBarMin - 60) { g_trade.PositionClose(pt); return; }
   datetime b0 = iTime(_Symbol, PERIOD_M30, 0); if(b0 == 0 || b0 == g_bar) return; g_bar = b0;
   if(has) return;
   MqlRates r[]; ArraySetAsSeries(r, true); if(CopyRates(_Symbol, PERIOD_M30, 1, 2, r) != 2) return;   // r[0] = just closed, r[1] = before it
   if(r[0].time + 1800 != b0) return;                 // the next bar must follow directly (no gap)
   if(!InWindow(NYMin(r[0].time))) return;
   bool bull = r[0].close > r[0].open && r[1].close < r[1].open && r[0].close >= r[1].open && r[0].open <= r[1].close;
   bool bear = r[0].close < r[0].open && r[1].close > r[1].open && r[0].close <= r[1].open && r[0].open >= r[1].close;
   if(!bull && !bear) return;
   double size = r[0].high - r[0].low; if(size <= 0 || size > InpMaxRangePct / 100.0 * r[0].close) return;
   if(InpSideMode == 3) { bull = (MathRand() % 2 == 0); bear = !bull; }
   double tpm = InpTargetMult, slm = InpStopMult;
   if(InpSideMode == 4) { bool t = bull; bull = bear; bear = t; tpm = InpStopMult; slm = InpTargetMult; }
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double v = Lots(slm * size); if(v <= 0) return;
   if(bull) g_trade.Buy(v, _Symbol, 0, NormalizeDouble(k.ask - slm * size, _Digits), NormalizeDouble(k.ask + tpm * size, _Digits), "EEN");
   else     g_trade.Sell(v, _Symbol, 0, NormalizeDouble(k.bid + slm * size, _Digits), NormalizeDouble(k.bid - tpm * size, _Digits), "EEN");
  }
