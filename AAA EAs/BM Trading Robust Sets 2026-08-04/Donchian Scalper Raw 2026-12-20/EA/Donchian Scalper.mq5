// Calyx research: AlgoTradingHub "Donchian Channel Scalper" template rules (RULES.md, frozen 2026-12-20). RESEARCH ONLY. Never attach to a live chart.
// M1 close beyond the 175-bar H1 Donchian channel (two H1 bars back) -> market entry; SL 0.5% / TP 1.0% of price; trail 0.1% after +0.5%; re-arm at the middle.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input double InpRiskPercent = 1.0;
input int    InpChannelBars = 175;
input double InpStopPct = 0.5;
input double InpTargetPct = 1.0;
input bool   InpTrail = true;
input double InpTrailStartPct = 0.5;
input double InpTrailDistPct = 0.1;
input bool   InpAllowLong = true;
input bool   InpAllowShort = true;
input bool   InpRandomSide = false;     // control: same signal times, executed side random
input int    InpSeed = 1;
input long   InpMagic = 26122001;

CTrade g_trade;
datetime g_lastM1 = 0;
bool g_armL = true, g_armS = true;

// slot = the signal side that opened the position ("L" / "S" in the comment); with InpRandomSide the executed side can differ
bool SlotPosition(const string slot, ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic && StringFind(PositionGetString(POSITION_COMMENT), "DCS" + slot) == 0)
        { ticket = t; return true; }
     }
   return false;
  }

double Lots(ENUM_ORDER_TYPE type, double entry, double stop)
  {
   double one = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, stop, one) || MathAbs(one) <= 0.0) return 0.0;
   double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / MathAbs(one);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double v = MathFloor((MathMin(raw, mx) + 1e-9) / st) * st;
   return (v < mn ? 0.0 : v);
  }

double Channel(bool upper, int shift)
  {
   int i = upper ? iHighest(_Symbol, PERIOD_H1, MODE_HIGH, InpChannelBars, shift) : iLowest(_Symbol, PERIOD_H1, MODE_LOW, InpChannelBars, shift);
   if(i < 0) return 0.0;
   return upper ? iHigh(_Symbol, PERIOD_H1, i) : iLow(_Symbol, PERIOD_H1, i);
  }

void TrailAll()
  {
   if(!InpTrail) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      string c = PositionGetString(POSITION_COMMENT); int p = StringFind(c, "c=");
      double sc = (p >= 0 ? StringToDouble(StringSubstr(c, p + 2)) : PositionGetDouble(POSITION_PRICE_OPEN));
      if(sc <= 0) sc = PositionGetDouble(POSITION_PRICE_OPEN);
      int d = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1);
      double op = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      double px = (d > 0 ? k.bid : k.ask);
      if(d * (px - op) < sc * InpTrailStartPct / 100.0) continue;
      double ns = NormalizeDouble(px - d * sc * InpTrailDistPct / 100.0, dg);
      if(d * (px - ns) <= lvl) continue;
      if(sl > 0 && d * (ns - sl) < _Point) continue;
      if(!g_trade.PositionModify(t, ns, tp)) Print("DCS trail modify failed: ", g_trade.ResultRetcodeDescription());
     }
  }

void Open(const string slot, int side, double sigClose)
  {
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double sl = NormalizeDouble(sigClose * (1.0 - side * InpStopPct / 100.0), dg), tp = NormalizeDouble(sigClose * (1.0 + side * InpTargetPct / 100.0), dg);
   double entry = (side > 0 ? k.ask : k.bid);
   if(side * (entry - sl) <= 0 || side * (tp - entry) <= 0) { Print("DCS skip: fill beyond SL/TP"); return; }
   double v = Lots(side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, entry, sl); if(v <= 0) { Print("DCS skip: below minimum lot"); return; }
   string cm = StringFormat("DCS%s c=%.2f", slot, sigClose);
   bool ok = (side > 0 ? g_trade.Buy(v, _Symbol, 0, sl, tp, cm) : g_trade.Sell(v, _Symbol, 0, sl, tp, cm));
   if(!ok) Print("DCS order rejected: ", g_trade.ResultRetcodeDescription());
   else PrintFormat("DCS_ENTRY %s side=%d e=%.2f sl=%.2f tp=%.2f c=%.2f v=%.2f", slot, side, entry, sl, tp, sigClose, v);
  }

int OnInit()
  {
   if(InpRiskPercent <= 0 || InpStopPct <= 0 || InpChannelBars < 2) return INIT_PARAMETERS_INCORRECT;
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("DCS_SPEC chan=%d sl=%.2f tp=%.2f trail=%d start=%.2f dist=%.2f long=%d short=%d random=%d seed=%d",
               InpChannelBars, InpStopPct, InpTargetPct, InpTrail, InpTrailStartPct, InpTrailDistPct, InpAllowLong, InpAllowShort, InpRandomSide, InpSeed);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   TrailAll();
   datetime m0 = iTime(_Symbol, PERIOD_M1, 0); if(m0 <= 0 || m0 == g_lastM1) return; g_lastM1 = m0;
   double c1 = iClose(_Symbol, PERIOD_M1, 1);
   double up2 = Channel(true, 2), lo2 = Channel(false, 2), up1 = Channel(true, 1), lo1 = Channel(false, 1);
   if(c1 <= 0 || up2 <= 0 || lo2 <= 0 || up1 <= 0 || lo1 <= 0) return;
   double mid = (up1 + lo1) / 2.0;
   ulong t;
   bool hasL = SlotPosition("L", t), hasS = SlotPosition("S", t);
   // template hold order: disarm while the slot's position is open, else re-arm on a close beyond the middle (evaluated before the entries)
   if(hasL) g_armL = false; else if(c1 < mid) g_armL = true;
   if(hasS) g_armS = false; else if(c1 > mid) g_armS = true;
   if(InpAllowLong && !hasL && g_armL && c1 > up2)
     { int side = (InpRandomSide ? ((MathRand() & 1) == 1 ? 1 : -1) : 1); Open("L", side, c1); }
   if(InpAllowShort && !hasS && g_armS && c1 < lo2)
     { int side = (InpRandomSide ? ((MathRand() & 1) == 1 ? 1 : -1) : -1); Open("S", side, c1); }
  }
