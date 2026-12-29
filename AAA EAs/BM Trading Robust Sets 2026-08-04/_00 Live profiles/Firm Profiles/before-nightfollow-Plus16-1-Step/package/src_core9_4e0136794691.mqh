// Calyx: quant_launch "Gold Breakout" rules (RULES.md, frozen 2026-12-03). v1.20 = live build for Best 1-Step (owner 2026-12-03: "add A to the best 1-step profile").
// 72-bar direction filter, stop order at the 210-bar extreme, SL 3.9 ATR / TP 4.2 ATR, 2.5 ATR trail, flat before the end of the day.
#property version "1.30"   // RESEARCH 2026-12-10: InpTogether (buy stop at the channel high AND sell stop at the channel low at the same time)
//   // v1.10 (2026-12-03 optimisation): InpSide, InpD1Trend, InpMaxPerDay; defaults = v1.00
// v1.20 (2026-12-03 live): (1) broker clock: hours / flat / day count in UTC (tester = InpServerUtcOffsetHours, Exness tester 0; live = TimeTradeServer - TimeGMT);
//   (2) D1 trend from UTC days built from chart bars when the broker is not on UTC (or InpD1FromBars); (3) InpVirtualStop: hold the stop level in the EA
//   and enter at market when price reaches it (prop guards refuse pending orders). Defaults on a UTC server = v1.10.
// v1.21 (2026-12-04 owner: "keeps cancelling and re-creating the buy stops each 30 min ... if the same order would be re-created don't create it"):
//   InpSameLevel: when the pending order already sits at the same price, 0 = v1.20 (delete + place again whenever SL / volume moved),
//   1 = keep it and its volume, move SL / TP in place (OrderModify), 2 = keep it unchanged (volume / SL / TP from the bar it was placed on).
//   A new order is placed only when the level (or the direction) changes. Nothing is sent when nothing changed.
#property strict
#include "FTMO_Trade.mqh"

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
input int    InpMaxPerDay = 0;          // max entries per UTC day, 0 = unlimited (v1.00)
input bool   InpVirtualStop = false;    // v1.20: true = no pending order; market entry when the ask (long) / bid (short) reaches the level
input bool   InpD1FromBars = false;     // v1.20: true = D1 trend from UTC days of chart bars even on a UTC server (test switch)
input int    InpServerUtcOffsetHours = 0;   // v1.20: tester only (Exness tester = UTC); live uses the broker clock
input int    InpSameLevel = 2;           // v1.21: same price pending order: 0 re-create (v1.20), 1 keep + move SL/TP, 2 keep unchanged
input bool   InpTogether = false;        // v1.30 research: both stop orders together, no direction / D1 filter; a fill cancels the other order
input bool   InpWeekdaysOnly = false;      // Steady 12 BTC 2026-12-25: true = no orders / positions on Saturday + Sunday (UTC); FTMO BTCUSD has Saturday breaks > 2 h
input bool   InpAdaptivePortfolioControls = false;   // v1.20: unused, kept for the installers' preset checks

CTrade g_trade;
int g_atr = INVALID_HANDLE, g_d1 = INVALID_HANDLE;
datetime g_last = 0;
bool g_gb_retry = false, g_gb_retrying = false; datetime g_gb_bar = 0, g_gb_try = 0;   // audit step 7 2026-12-14: retry a rejected placement within the same bar
int g_rule = 0, g_dir = 0;
int g_vdir = 0; double g_vlevel = 0, g_vsl = 0, g_vtp = 0, g_vvol = 0;   // v1.20 virtual stop

int SrvOff()
  {
   if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours * 3600;
   datetime s = TimeTradeServer(), u = TimeGMT(); if(s <= 0 || u <= 0) return InpServerUtcOffsetHours * 3600;
   return (int)MathRound((double)(s - u) / 1800.0) * 1800;
  }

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

ulong OwnPendingType(int want)
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = OrderGetTicket(i);
      if(t > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic && (int)OrderGetInteger(ORDER_TYPE) == want) return t;
     }
   return 0;
  }

void DeletePendings() { g_vdir = 0; int ty; ulong t; while((t = OwnPending(ty)) > 0) { if(!g_trade.OrderDelete(t)) break; } }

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
   if(raw <= 0.0) return 0.0;
   if(v < mn - 1e-12) return mn;   // Best 1-Step FTMO 2026-12-09: ask for the broker minimum lot; the guard trades it only if it risks <= FTMOMinLotMaxMultiple x the cap
   return v;
  }

int MinutesUtc(datetime t) { MqlDateTime m; TimeToStruct(t, m); return m.hour * 60 + m.min; }

// v1.20: yesterday's UTC-day close and the SMA of the last InpD1Period completed UTC-day closes, from chart bars (= iClose / iMA on D1 on a UTC server)
bool D1FromBars(double &dc, double &ma)
  {
   int off = SrvOff(); long today = (long)(TimeCurrent() - off) / 86400;
   int need = (int)MathCeil((InpD1Period + 6) * 1.6 * 1440.0 / MathMax(1, PeriodSeconds(_Period) / 60)) + 10;
   MqlRates r[]; ArraySetAsSeries(r, true); int n = CopyRates(_Symbol, _Period, 1, need, r); if(n <= 0) return false;
   double closes[]; ArrayResize(closes, 0); long cur = -1;
   for(int i = 0; i < n; i++)
     {
      long d = (long)(r[i].time - off) / 86400; if(d >= today) continue;
      if(d != cur) { cur = d; int k = ArraySize(closes); ArrayResize(closes, k + 1); closes[k] = r[i].close; if(k + 1 >= InpD1Period) break; }
     }
   if(ArraySize(closes) < InpD1Period) return false;
   double sum = 0; for(int k = 0; k < InpD1Period; k++) sum += closes[k]; dc = closes[0]; ma = sum / InpD1Period; return true;
  }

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
   datetime now = TimeCurrent(); int off = SrvOff(); datetime d0 = now - (datetime)(((long)now - off) % 86400); int n = 0;   // v1.20: UTC day
   if(!HistorySelect(d0, TimeCurrent() + 60)) return 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t > 0 && HistoryDealGetInteger(t, DEAL_MAGIC) == InpMagic && HistoryDealGetString(t, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN) n++;
     }
   return n;
  }

void PlaceSide(int dir, double atr, int hi, int lo, int dg, MqlTick &k, double lvl)
  {
   int want = (dir > 0 ? ORDER_TYPE_BUY_STOP : ORDER_TYPE_SELL_STOP); ulong ot = OwnPendingType(want);
   double level = NormalizeDouble(dir > 0 ? iHigh(_Symbol, _Period, hi) : iLow(_Symbol, _Period, lo), dg);
   double sl = NormalizeDouble(level - dir * InpStopATR * atr, dg), tp = (InpTargetATR > 0 ? NormalizeDouble(level + dir * InpTargetATR * atr, dg) : 0.0);
   bool valid = (dir > 0 ? level > k.ask + lvl : level < k.bid - lvl);
   if(!valid && g_gb_retrying && ot == 0 && (dir > 0 ? k.ask >= level : k.bid <= level) && (dir > 0 ? k.ask - level : level - k.bid) <= 0.10 * MathAbs(level - sl))
     {   // audit step 7: the order was rejected and price reached the level meanwhile: market entry while within 10% of the stop distance
      double mv = Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, dir > 0 ? k.ask : k.bid, sl);
      if(mv > 0) { bool mok = (dir > 0 ? g_trade.Buy(mv, _Symbol, 0.0, sl, tp, "GBQL") : g_trade.Sell(mv, _Symbol, 0.0, sl, tp, "GBQL"));
                   if(mok) Print("GBQL: setup kept after a rejected order - market entry at ", DoubleToString(dir > 0 ? k.ask : k.bid, dg), " (level ", DoubleToString(level, dg), ")");
                   else { Print("GBQL market entry rejected: ", g_trade.ResultRetcodeDescription()); g_gb_retry = true; g_gb_bar = iTime(_Symbol, _Period, 0); g_gb_try = TimeCurrent(); } }
      return;
     }
   double v = (valid ? Lots(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, level, sl) : 0.0);
   if(!valid || v <= 0) { if(ot > 0) g_trade.OrderDelete(ot); return; }
   if(ot > 0)
     {
      if(OrderSelect(ot) && MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - level) < _Point && InpSameLevel == 2 && FTMOStopStillAdmitted(ot)) return;
      g_trade.OrderDelete(ot);
     }
   bool ok = (dir > 0 ? g_trade.BuyStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL") : g_trade.SellStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL"));
   if(!ok) { Print("GBQL order rejected: ", g_trade.ResultRetcodeDescription(), " - retrying within this bar"); g_gb_retry = true; g_gb_bar = iTime(_Symbol, _Period, 0); g_gb_try = TimeCurrent(); }   // audit step 7
  }

void Together(int mins)
  {
   bool hours = mins >= InpFirstEntryHour * 60 && mins < InpLastEntryHour * 60;
   if(!hours || (InpMaxPerDay > 0 && EntriesToday() >= InpMaxPerDay)) { DeletePendings(); return; }
   double atr = Atr(); if(atr <= 0) return;
   int hi = iHighest(_Symbol, _Period, MODE_HIGH, InpChannelBars, 1), lo = iLowest(_Symbol, _Period, MODE_LOW, InpChannelBars, 1);
   if(hi < 0 || lo < 0) return;
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS); double lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   PlaceSide(1, atr, hi, lo, dg, k, lvl); PlaceSide(-1, atr, hi, lo, dg, k, lvl);
  }

void OnTick()
  {
   g_gb_retrying = false;   // audit step 7: re-run this bar's placement every 2 s after a rejection (same bar only)
   if(g_gb_retry) { if(iTime(_Symbol, _Period, 0) != g_gb_bar) g_gb_retry = false; else if(TimeCurrent() - g_gb_try >= 2) { g_gb_try = TimeCurrent(); g_gb_retry = false; g_last = 0; g_gb_retrying = true; } }
   datetime now = TimeCurrent(); int off = SrvOff(); int mins = MinutesUtc(now - off);   // v1.20: UTC minutes on any broker
   if(InpDailyFlat && mins >= InpFlatHour * 60 + InpFlatMinute) { CloseAll(); return; }
   if(InpWeekdaysOnly) { MqlDateTime wu; TimeToStruct(now - off, wu); if(wu.day_of_week == 0 || wu.day_of_week == 6) { CloseAll(); return; } }   // Steady 12 BTC: weekdays only (UTC)
   Trail();
   if(InpTogether) { ulong tt; int td; if(OwnPosition(tt, td) && OrdersTotal() > 0) DeletePendings(); }   // a fill cancels the other order at once
   if(InpVirtualStop && g_vdir != 0)   // v1.20: the held stop level; one fill per armed bar, like the pending order
     {
      ulong vt; int vd; MqlTick q;
      if(OwnPosition(vt, vd)) g_vdir = 0;
      else if(SymbolInfoTick(_Symbol, q) && ((g_vdir > 0 && q.ask >= g_vlevel) || (g_vdir < 0 && q.bid <= g_vlevel)))
        {
         int vdir = g_vdir; g_vdir = 0;
         bool vok = (vdir > 0 ? g_trade.Buy(g_vvol, _Symbol, 0.0, g_vsl, g_vtp, "GBQL") : g_trade.Sell(g_vvol, _Symbol, 0.0, g_vsl, g_vtp, "GBQL"));
         if(!vok) Print("GBQL market entry rejected: ", g_trade.ResultRetcodeDescription());
        }
     }
   datetime b0 = iTime(_Symbol, _Period, 0); if(b0 <= 0 || b0 == g_last) return; g_last = b0;
   double c1 = iClose(_Symbol, _Period, 1), cN = iClose(_Symbol, _Period, 1 + InpDirBars);
   if(c1 <= 0 || cN <= 0) return;
   int rule = (c1 > cN ? 1 : (c1 < cN ? -1 : 0));
   if(rule != g_rule) { g_rule = rule; g_dir = (InpRandomDirection && rule != 0 ? ((MathRand() & 1) == 1 ? 1 : -1) : rule); }
   int dir = g_dir;
   if((InpSide == 1 && dir < 0) || (InpSide == 2 && dir > 0)) dir = 0;
   if(InpD1Trend && dir != 0)
     {
      double ma[1]; double dc = 0, mav = 0;
      bool okd = false;
      if(InpD1FromBars || SrvOff() != 0) okd = D1FromBars(dc, mav);   // v1.20: UTC days on a non-UTC broker
      else { dc = iClose(_Symbol, PERIOD_D1, 1); okd = (CopyBuffer(g_d1, 0, 1, 1, ma) == 1); if(okd) mav = ma[0]; }
      if(!okd || dc <= 0) dir = 0;
      else if((dc > mav && dir < 0) || (dc < mav && dir > 0) || dc == mav) dir = 0;
     }
   ulong pt; int pd;
   if(OwnPosition(pt, pd)) { DeletePendings(); return; }
   if(InpTogether) { Together(mins); return; }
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
   if(InpVirtualStop)   // v1.20: arm the level instead of placing the order (re-armed each bar at the new level / volume)
     {
      if(ot > 0) DeletePendings();
      g_vdir = dir; g_vlevel = level; g_vsl = sl; g_vtp = tp; g_vvol = v; return;
     }
   if(ot > 0)
     {
      if(OrderSelect(ot) && MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - level) < _Point)
        {
         bool samesl = MathAbs(OrderGetDouble(ORDER_SL) - sl) < _Point, same = samesl && MathAbs(OrderGetDouble(ORDER_TP) - tp) < _Point;
         bool keep = FTMOStopStillAdmitted(ot);   // Best 1-Step FTMO 2026-12-09: same level -> keep the real stop only while every guard check still admits it
         if(keep && samesl && MathAbs(OrderGetDouble(ORDER_VOLUME_CURRENT) - v) < 1e-9) return;            // same price / SL / volume: kept (the v1.20 test, TP not compared)
         if(keep && InpSameLevel == 2) return;                                                              // v1.21: same level, keep the order as placed
         if(InpSameLevel == 1)
           {
            if(same || g_trade.OrderModify(ot, level, sl, tp, ORDER_TIME_GTC, 0)) return;            // v1.21: same level, move SL / TP only
            Print("GBQL modify rejected: ", g_trade.ResultRetcodeDescription(), " - placing the order again");
           }
        }
      DeletePendings();   // level changed (or InpSameLevel 0): delete and place again
     }
   bool ok = (dir > 0 ? g_trade.BuyStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL") : g_trade.SellStop(v, level, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "GBQL"));
   if(!ok) { Print("GBQL order rejected: ", g_trade.ResultRetcodeDescription(), " - retrying within this bar"); g_gb_retry = true; g_gb_bar = iTime(_Symbol, _Period, 0); g_gb_try = TimeCurrent(); }   // audit step 7
  }
