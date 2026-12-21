// Calyx research: AlgoTradingHub "ATR Expansion XAUUSD" template (G3, 33018) - RULES.md frozen 2026-12-21. RESEARCH ONLY - never attach to a live chart.
// On each new H1 bar: the bar that just closed has range > InpMult x ATR (simple average of the true range over InpAtrBars bars, ending at the bar before it).
// Bullish with upper wick <= InpWickPct of the range -> buy at market; bearish with lower wick <= InpWickPct -> sell. SL 1% / TP 2% of price. 1% balance risk.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpMult = 2.5;
input int    InpAtrBars = 120;
input double InpWickPct = 0.20;
input double InpSLPct = 1.0;
input double InpTPPct = 2.0;
input double InpRiskPercent = 1.0;
input bool   InpOnePosition = true;       // template: one position at a time (assumption)
input bool   InpRandomSide = false;       // control: same signal bars, random direction
input bool   InpNoWick = false;           // sensitivity: ignore the wick condition (direction = candle colour)
input int    InpSeed = 1;
input long   InpMagic = 26122103;

CTrade g_trade; datetime g_bar = 0; ulong g_seen = 0;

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
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("AX_SPEC mult=%.2f atr=%d wick=%.2f sl=%.2f tp=%.2f one=%d random=%d nowick=%d seed=%d", InpMult, InpAtrBars, InpWickPct, InpSLPct, InpTPPct, InpOnePosition, InpRandomSide, InpNoWick, InpSeed);
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   ulong pt = 0; bool has = OwnPosition(pt);
   if(has && pt != g_seen) { g_seen = pt; PrintFormat("AX_ENTRY e=%.3f sl=%.3f", PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL)); }
   datetime b0 = iTime(_Symbol, PERIOD_H1, 0); if(b0 == 0 || b0 == g_bar) return;
   MqlRates r[]; ArraySetAsSeries(r, true);
   if(CopyRates(_Symbol, PERIOD_H1, 1, InpAtrBars + 2, r) != InpAtrBars + 2) return;   // r[0] = bar that just closed
   g_bar = b0;
   double tr = 0; for(int i = 1; i <= InpAtrBars; i++) tr += MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close);
   double atr = tr / InpAtrBars, rng = r[0].high - r[0].low; if(atr <= 0 || rng <= InpMult * atr) return;
   int side = 0;
   if(r[0].close > r[0].open && (InpNoWick || r[0].high - r[0].close <= InpWickPct * rng)) side = 1;
   if(r[0].close < r[0].open && (InpNoWick || r[0].close - r[0].low <= InpWickPct * rng)) side = -1;
   if(side == 0) return;
   if(InpRandomSide) side = (MathRand() % 2 == 0 ? 1 : -1);
   if(InpOnePosition && has) { Print("AX_SKIP position open"); return; }
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double e = side > 0 ? k.ask : k.bid, d = e * InpSLPct / 100.0, tp = e * InpTPPct / 100.0, v = Lots(d); if(v <= 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool ok = side > 0 ? g_trade.Buy(v, _Symbol, 0, NormalizeDouble(e - d, dg), NormalizeDouble(e + tp, dg), "AX") : g_trade.Sell(v, _Symbol, 0, NormalizeDouble(e + d, dg), NormalizeDouble(e - tp, dg), "AX");
   if(ok) PrintFormat("AX_SIGNAL side=%d range=%.2f atr=%.2f lots=%.2f", side, rng, atr, v);
  }
