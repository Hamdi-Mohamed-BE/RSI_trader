// Calyx research: quant_launch "Gold Breakout" reel rules (RULES.md, frozen 2026-12-03). RESEARCH ONLY. Never attach to a live chart.
// 72-bar direction filter, stop order at the 210-bar extreme, SL 3.9 ATR / TP 4.2 ATR, 2.5 ATR trail, flat before the end of the day.
#property version "1.10"   // v1.10 (2026-12-03 optimisation): InpSide, InpD1Trend, InpMaxPerDay; defaults = v1.00
#property strict
#include <Trade/Trade.mqh>

input double InpRiskPercent = 1.0;
input int    InpDirBars = 72;
input int    InpChannelBars = 210;
input int    InpAtrPeriod = 14;
input double InpStopATR = 3.9;
input double InpTargetATR = 4.2;
input double InpTrailATR = 2.5;
input int    InpTrailMode = 1;          // 0 none, 1 immediate, 2 after InpTrailStartATR profit
input double InpTrailStartATR = 1.0;
input bool   InpDailyFlat = true;
input int    InpFlatHour = 20;
input int    InpFlatMinute = 45;
input int    InpFirstEntryHour = 1;
input int    InpLastEntryHour = 20;     // no new orders from this hour
input bool   InpRandomDirection = false;
input int    InpSeed = 1;
input long   InpMagic = 26120301;
input int    InpSide = 0;               // 0 both (v1.00), 1 long only, 2 short only
input bool   InpD1Trend = false;        // trade only with yesterday's D1 close vs D1 SMA(InpD1Period)
input int    InpD1Period = 20;
input int    InpMaxPerDay = 0;          // max entries per server day, 0 = unlimited (v1.00)

CTrade g_trade;
int g_atr = INVALID_HANDLE, g_d1 = INVALID_HANDLE;
datetime g_last = 0;
int g_rule = 0, g_dir = 0;

bool OwnPosition(ulong &ticket, int &dir)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
        { ticket = t; dir = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1); return true; }
     }
   return false;
  }

ulong OwnPending(int &type)
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = OrderGetTicket(i);
      if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic) { type = (int)OrderGetInteger(ORDER_TYPE); return t; }
     }
   return 0;
  }

void DeletePendings() { int ty; ulong t; while((t = OwnPending(ty)) > 0) { if(!g_trade.OrderDelete(t)) break; } }

void CloseAll()
  {
   ulong t; int d;
   while(OwnPosition(t, d)) { if(!g_trade.PositionClose(t)) break; }
   DeletePendings();
  }

double Atr() { double a[1]; return (CopyBuffer(g_atr, 0, 1, 1, a) == 1 ? a[0] : 0.0); }

double Lots(ENUM_ORDER_TYPE type, double entry, double stop)
  {
   double one = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, stop, one) || MathAbs(one) <= 0.0) return 0.0;
   double raw = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / MathAbs(one);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double v = MathFloor((MathMin(raw, mx) + 1e-9) / st) * st;
   return (v < mn ? 0.0 : v);
  }

int MinutesUtc(datetime t) { MqlDateTime m; TimeToStruct(t, m); return m.hour * 60 + m.min; }

void Trail()
  {
   if(InpTrailMode == 0) return;
   ulong t; int d; if(!OwnPosition(t, d)) return;
   double atr = Atr(); if(atr <= 0) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double op = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
   double px = (d > 0 ? k.bid : k.ask);
   if(InpTrailMode == 2 && d * (px - op) < InpTrailStartATR * atr) return;
   double ns = NormalizeDouble(px - d * InpTrailATR * atr, dg);
   double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(d * (px - ns) <= lvl) return;
   if(sl > 0 && d * (ns - sl) < 0.05 * atr) return;
   g_trade.PositionModify(t, ns, tp);
  }

int OnInit()
  {
   if(InpRiskPercent <= 0 || InpStopATR <= 0 || InpDirBars < 1 || InpChannelBars < 2) return INIT_PARAMETERS_INCORRECT;
   g_atr = iATR(_Symbol, _Period, InpAtrPeriod); if(g_atr == INVALID_HANDLE) return INIT_FAILED;
   if(InpD1Trend) { g_d1 = iMA(_Symbol, PERIOD_D1, InpD1Period, 0, MODE_SMA, PRICE_CLOSE); if(g_d1 == INVALID_HANDLE) return INIT_FAILED; }
   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(100); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("GBQL_SPEC tf=%d dir=%d chan=%d atr=%d sl=%.2f tp=%.2f trail=%.2f mode=%d flat=%d %02d:%02d random=%d seed=%d",
               _Period, InpDirBars, InpChannelBars, InpAtrPeriod, InpStopATR, InpTargetATR, InpTrailATR, InpTrailMode, InpDailyFlat, InpFlatHour, InpFlatMinute, InpRandomDirection, InpSeed);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r) { if(g_atr != INVALID_HANDLE) IndicatorRelease(g_atr); if(g_d1 != INVALID_HANDLE) IndicatorRelease(g_d1); }

int EntriesToday()
  {
   datetime d0 = TimeCurrent() - TimeCurrent() % 86400; int n = 0;
   if(!HistorySelect(d0, TimeCurrent() + 60)) return 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t > 0 && HistoryDealGetInteger(t, DEAL_MAGIC) == InpMagic && HistoryDealGetString(t, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN) n++;
     }
   return n;
  }

void OnTick()
  {
   datetime now = TimeCurrent(); int mins = MinutesUtc(now);
   if(InpDailyFlat && mins >= InpFlatHour * 60 + InpFlatMinute) { CloseAll(); return; }
   Trail();
   datetime b0 = iTime(_Symbol, _Period, 0); if(b0 <= 0 || b0 == g_last) return; g_last = b0;
   double c1 = iClose(_Symbol, _Period, 1), cN = iClose(_Symbol, _Period, 1 + InpDirBars);
   if(c1 <= 0 || cN <= 0) return;
   int rule = (c1 > cN ? 1 : (c1 < cN ? -1 : 0));
   if(rule != g_rule) { g_rule = rule; g_dir = (InpRandomDirection && rule != 0 ? ((MathRand() & 1) == 1 ? 1 : -1) : rule); }
   int dir = g_dir;
   if((InpSide == 1 && dir < 0) || (InpSide == 2 && dir > 0)) dir = 0;
   if(InpD1Trend && dir != 0)
     {
      double ma[1]; double dc = iClose(_Symbol, PERIOD_D1, 1);
      if(CopyBuffer(g_d1, 0, 1, 1, ma) != 1 || dc <= 0) dir = 0;
      else if((dc > ma[0] && dir < 0) || (dc < ma[0] && dir > 0) || dc == ma[0]) dir = 0;
     }
   ulong pt; int pd;
   if(OwnPosition(pt, pd)) { DeletePendings(); return; }
   bool hours = mins >= InpFirstEntryHour * 60 && mins < InpLastEntryHour * 60;
   if(dir != 0 && InpMaxPerDay > 0 && EntriesToday() >= InpMaxPerDay) dir = 0;
   if(dir == 0 || !hours) { DeletePendings(); return; }
   double atr = Atr(); if(atr <= 0) return;
   int hi = iHighest(_Symbol, _Period, MODE_HIGH, InpChannelBars, 1), lo = iLowest(_Symbol, _Period, MODE_LOW, InpChannelBars, 1);
   if(hi < 0 || lo < 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double level = NormalizeDouble(dir > 0 ? iHigh(_Symbol, _Period, hi) : iLow(_Symbol, _Period, lo), dg);
   double sl = NormalizeDouble(level - dir * InpStopATR * atr, dg), tp = (InpTargetATR > 0 ? NormalizeDouble(level + dir * InpTargetATR * atr, dg) : 0.0);
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   ENUM_ORDER_TYPE want = (dir > 0 ? ORDER_TYPE_BUY_STOP : ORDER_TYPE_SELL_STOP);
   int ty = -1; ulong ot = OwnPending(ty);
   if(ot > 0 && ty != want) { DeletePendings(); ot = 0; }
   bool valid = (dir > 0 ? level > k.ask + lvl : level < k.bid - lvl);
   if(!valid) { DeletePendings(); return; }
   double v = Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, level, sl); if(v <= 0) { DeletePendings(); return; }
   if(ot > 0)
     {
      if(OrderSelect(ot) && MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - level) < _Point && MathAbs(OrderGetDouble(ORDER_SL) - sl) < _Point && MathAbs(OrderGetDouble(ORDER_VOLUME_CURRENT) - v) < 1e-9) return;
      DeletePendings();   // re-price: volume can change with the new SL, so delete and place again
     }
   bool ok = (dir > 0 ? g_trade.BuyStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL") : g_trade.SellStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL"));
   if(!ok) Print("GBQL order rejected: ", g_trade.ResultRetcodeDescription());
  }
