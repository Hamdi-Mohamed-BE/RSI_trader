//+------------------------------------------------------------------+
//| FX Month End Hedge Research EA (raw test, RULES.md frozen 2026-12-21)
//| Melvin & Prins (2015) month-end equity re-hedging into the London 4 p.m. fix.
//| Research only: no guard, no installer.                            |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"
#include <Trade/Trade.mqh>

input int    InpMode        = 0;      // 0 MAIN month end, 1 EVERYDAY other weekdays, 2 random direction month end, 3 POST reversal after the fix
input int    InpSignalMode  = 0;      // 0 US500 - avg(DE30,UK100), 1 local index only
input string InpLocalIndex  = "DE30"; // local index for InpSignalMode 1
input double InpThreshold   = 0.0;    // min |S| (fraction, 0.02 = 2%)
input int    InpEntryHour   = 14;     // London
input int    InpEntryMin    = 0;
input int    InpExitHour    = 16;     // London
input int    InpExitMin     = 5;
input double InpStopATR     = 3.0;    // x ATR(14) H1
input double InpRiskPct     = 1.0;
input int    InpSeed        = 1;
input long   InpMagic       = 26122101;

CTrade trade;
int    atrH = INVALID_HANDLE;
int    lastTradeDay = -1;   // yyyymmdd of the last entry (London date)
bool   usdBase = false;

int LastSunday(int year, int month)
  {
   MqlDateTime d; d.year = year; d.mon = month; d.day = 31; d.hour = 0; d.min = 0; d.sec = 0;
   if(month == 4 || month == 6 || month == 9 || month == 11) d.day = 30;
   datetime t = StructToTime(d); MqlDateTime x; TimeToStruct(t, x);
   return d.day - x.day_of_week;
  }

bool UkDst(datetime utc)
  {
   MqlDateTime d; TimeToStruct(utc, d);
   if(d.mon < 3 || d.mon > 10) return false;
   if(d.mon > 3 && d.mon < 10) return true;
   int ls = LastSunday(d.year, d.mon);
   MqlDateTime s; s.year = d.year; s.mon = d.mon; s.day = ls; s.hour = 1; s.min = 0; s.sec = 0;
   datetime sw = StructToTime(s);
   return d.mon == 3 ? utc >= sw : utc < sw;
  }

datetime LondonTime(datetime utc) { return utc + (UkDst(utc) ? 3600 : 0); }

bool LastWeekdayOfMonth(const MqlDateTime &l)
  {
   if(l.day_of_week == 0 || l.day_of_week == 6) return false;
   datetime t = StructToTime(l);
   int add = (l.day_of_week == 5) ? 3 : 1;
   MqlDateTime n; TimeToStruct(t + add * 86400, n);
   return n.mon != l.mon;
  }

// month-to-date return of sym at time t (UTC): last M1 close before t / last D1 close of the previous month - 1
bool MonthToDate(string sym, datetime t, double &ret)
  {
   SymbolSelect(sym, true);
   MqlDateTime d; TimeToStruct(t, d); d.day = 1; d.hour = 0; d.min = 0; d.sec = 0; datetime m0 = StructToTime(d);
   MqlRates dr[]; ArraySetAsSeries(dr, true);
   if(CopyRates(sym, PERIOD_D1, m0 - 86400 * 10, m0 - 1, dr) < 1) { PrintFormat("NO D1 %s before %s", sym, TimeToString(m0)); return false; }
   double base = dr[0].close;
   MqlRates mr[]; ArraySetAsSeries(mr, true);
   if(CopyRates(sym, PERIOD_M1, t - 3600 * 6, t - 60, mr) < 1) { PrintFormat("NO M1 %s before %s", sym, TimeToString(t)); return false; }
   if(t - mr[0].time > 3600 * 3) { PrintFormat("STALE M1 %s %s", sym, TimeToString(mr[0].time)); return false; }
   if(base <= 0) return false;
   ret = mr[0].close / base - 1.0; return true;
  }

bool Signal(datetime t, double &s)
  {
   double us, a, b;
   if(!MonthToDate("US500", t, us)) return false;
   if(InpSignalMode == 1) { if(!MonthToDate(InpLocalIndex, t, a)) return false; s = us - a; return true; }
   if(!MonthToDate("DE30", t, a) || !MonthToDate("UK100", t, b)) return false;
   s = us - 0.5 * (a + b); return true;
  }

double Lots(double stopDist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(tv <= 0 || ts <= 0 || stopDist <= 0) return 0;
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double lots = risk / (stopDist / ts * tv);
   lots = MathCeil(lots / step - 1e-9) * step;
   return MathMax(mn, MathMin(mx, NormalizeDouble(lots, 2)));
  }

bool HasPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetSymbol(i) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) return true;
   return false;
  }

void CloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetSymbol(i) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         trade.PositionClose(PositionGetInteger(POSITION_TICKET));
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(50);
   atrH = iATR(_Symbol, PERIOD_H1, 14);
   usdBase = StringSubstr(_Symbol, 0, 3) == "USD";
   MathSrand(InpSeed);
   SymbolSelect("US500", true); SymbolSelect("DE30", true); SymbolSelect("UK100", true);
   if(InpSignalMode == 1) SymbolSelect(InpLocalIndex, true);
   return atrH == INVALID_HANDLE ? INIT_FAILED : INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime utc = TimeCurrent(); datetime lt = LondonTime(utc); MqlDateTime l; TimeToStruct(lt, l);
   int mins = l.hour * 60 + l.min;
   int eH = InpEntryHour, eM = InpEntryMin, xH = InpExitHour, xM = InpExitMin;
   if(InpMode == 3) { eH = InpExitHour; eM = InpExitMin; xH = 18; xM = 0; }
   int entryMin = eH * 60 + eM, exitMin = xH * 60 + xM;
   if(HasPosition())
     {
      if(mins >= exitMin || mins < entryMin) CloseAll();
      return;
     }
   int today = l.year * 10000 + l.mon * 100 + l.day;
   if(today == lastTradeDay || mins < entryMin || mins >= entryMin + 30) return;
   bool me = LastWeekdayOfMonth(l);
   if(l.day_of_week == 0 || l.day_of_week == 6) return;
   if(InpMode == 1 ? me : !me) return;
   lastTradeDay = today;
   // signal measured at the 14:00 London entry time (also for POST)
   MqlDateTime s0 = l; s0.hour = InpEntryHour; s0.min = InpEntryMin; s0.sec = 0;
   datetime sigUtc = StructToTime(s0) - (UkDst(utc) ? 3600 : 0);
   double s;
   if(!Signal(sigUtc, s)) return;
   if(MathAbs(s) < InpThreshold) { PrintFormat("SKIP %d |S| %.4f < threshold", today, s); return; }
   bool sellUsd = s > 0;
   if(InpMode == 2) sellUsd = (MathRand() % 2) == 0;
   if(InpMode == 3) sellUsd = !sellUsd;
   bool buyPair = usdBase ? !sellUsd : sellUsd;
   double atr[]; ArraySetAsSeries(atr, true);
   if(CopyBuffer(atrH, 0, 1, 1, atr) < 1 || atr[0] <= 0) { Print("NO ATR"); return; }
   double dist = InpStopATR * atr[0], lots = Lots(dist);
   if(lots <= 0) return;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   string c = StringFormat("MEH S=%.4f", s);
   bool ok = buyPair ? trade.Buy(lots, _Symbol, ask, NormalizeDouble(ask - dist, dg), 0, c)
                     : trade.Sell(lots, _Symbol, bid, NormalizeDouble(bid + dist, dg), 0, c);
   PrintFormat("ENTRY %d %s S=%.4f lots %.2f stop %.5f ok=%d", today, buyPair ? "BUY" : "SELL", s, lots, dist, ok);
  }
//+------------------------------------------------------------------+
