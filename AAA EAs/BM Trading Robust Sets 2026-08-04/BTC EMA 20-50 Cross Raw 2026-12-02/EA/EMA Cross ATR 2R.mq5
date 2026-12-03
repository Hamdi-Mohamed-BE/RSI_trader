// Calyx research: literal MT5 translation of the pasted Pine script "20/50 EMA Crossover - ATR Stop / 2R" (RULES.md, frozen 2026-12-02). RESEARCH ONLY.
// Signal on the closed bar (EMA fast crosses EMA slow), market entry at the next bar's open (TradingView default fill), opposite signal reverses,
// stop = entry -/+ 1.5 x ATR(14, Wilder/RMA as ta.atr) of the signal bar, target = 2 x that distance. Fixed volume.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpFast = 20;
input int    InpSlow = 50;
input int    InpAtrLen = 14;
input double InpAtrMult = 1.5;
input double InpRR = 2.0;
input double InpLots = 1.0;
input bool   InpRandomDirection = false;
input int    InpSeed = 1;
input long   InpMagic = 26120202;

CTrade g_trade;
int g_ema_f = INVALID_HANDLE, g_ema_s = INVALID_HANDLE;
datetime g_last = 0;

double WilderAtr(int shift)   // RMA of true range, seeded with an SMA of the first InpAtrLen values (as TradingView ta.atr)
  {
   int need = InpAtrLen * 30; MqlRates r[]; ArraySetAsSeries(r, true);
   int n = CopyRates(_Symbol, _Period, shift, need + 1, r); if(n < InpAtrLen + 2) return 0;
   double atr = 0; int start = n - 2;   // oldest usable index (needs a previous close)
   double sum = 0; int k = 0;
   for(int i = start; i >= 0; i--)
     {
      double tr = MathMax(r[i].high, r[i + 1].close) - MathMin(r[i].low, r[i + 1].close);
      if(k < InpAtrLen) { sum += tr; k++; if(k == InpAtrLen) atr = sum / InpAtrLen; continue; }
      atr = (atr * (InpAtrLen - 1) + tr) / InpAtrLen;
     }
   return atr;
  }

int PosDir()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1);
     }
   return 0;
  }

void CloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) g_trade.PositionClose(t);
     }
  }

int OnInit()
  {
   g_trade.SetExpertMagicNumber(InpMagic); g_trade.SetDeviationInPoints(1000); MathSrand(InpSeed);
   g_ema_f = iMA(_Symbol, _Period, InpFast, 0, MODE_EMA, PRICE_CLOSE); g_ema_s = iMA(_Symbol, _Period, InpSlow, 0, MODE_EMA, PRICE_CLOSE);
   return (g_ema_f == INVALID_HANDLE || g_ema_s == INVALID_HANDLE) ? INIT_FAILED : INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime b0 = iTime(_Symbol, _Period, 0); if(b0 <= 0 || b0 == g_last) return; g_last = b0;
   double f[2], s[2];
   if(CopyBuffer(g_ema_f, 0, 1, 2, f) != 2 || CopyBuffer(g_ema_s, 0, 1, 2, s) != 2) return;   // f[0] = bar 2, f[1] = bar 1 (closed signal bar)
   int sig = 0;
   if(f[1] > s[1] && f[0] <= s[0]) sig = 1;
   else if(f[1] < s[1] && f[0] >= s[0]) sig = -1;
   if(sig == 0) return;
   double dist = WilderAtr(1) * InpAtrMult; if(dist <= 0) return;
   if(InpRandomDirection) sig = ((MathRand() & 1) == 1 ? 1 : -1);
   int cur = PosDir();
   if(cur == sig) return;              // strategy.entry in the same direction adds nothing (pyramiding = 0)
   if(cur != 0) CloseAll();            // reversal
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double e = (sig > 0 ? k.ask : k.bid);
   double sl = NormalizeDouble(e - sig * dist, dg), tp = NormalizeDouble(e + sig * dist * InpRR, dg);
   string c = StringFormat("EMAX r=%.2f", dist);
   if(sig > 0) g_trade.Buy(InpLots, _Symbol, 0, sl, tp, c); else g_trade.Sell(InpLots, _Symbol, 0, sl, tp, c);
  }
