//+------------------------------------------------------------------+
//| FX Home Hours Research EA = FX Fix Flow EA v1.00 unchanged, windows set by inputs (RULES.md frozen 2026-12-21)
//| USD up before the London 4 p.m. fix (PRE), down after it (POST).
//| Research only: no guard, no installer.                            |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"
#include <Trade/Trade.mqh>

input bool   InpPre        = true;   // buy USD 14:00 -> 16:00 London
input bool   InpPost       = true;   // sell USD 16:02 -> 18:00 London
input int    InpPreStart   = 840;    // London minutes
input int    InpPreEnd     = 960;
input int    InpPostStart  = 962;
input int    InpPostEnd    = 1080;
input int    InpDirMode    = 0;      // 0 rule, 1 random direction
input int    InpSeed       = 1;
input double InpStopATR    = 3.0;
input double InpRiskPct    = 1.0;
input long   InpMagic      = 26122102;

CTrade trade;
int  atrH = INVALID_HANDLE;
bool usdBase = false;
int  lastPre = -1, lastPost = -1;

int LastSunday(int year, int month)
  {
   MqlDateTime d; d.year = year; d.mon = month; d.day = 31; d.hour = 0; d.min = 0; d.sec = 0;
   datetime t = StructToTime(d); MqlDateTime x; TimeToStruct(t, x);
   return d.day - x.day_of_week;
  }

bool UkDst(datetime utc)
  {
   MqlDateTime d; TimeToStruct(utc, d);
   if(d.mon < 3 || d.mon > 10) return false;
   if(d.mon > 3 && d.mon < 10) return true;
   MqlDateTime s; s.year = d.year; s.mon = d.mon; s.day = LastSunday(d.year, d.mon); s.hour = 1; s.min = 0; s.sec = 0;
   datetime sw = StructToTime(s);
   return d.mon == 3 ? utc >= sw : utc < sw;
  }

double Lots(double stopDist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(tv <= 0 || ts <= 0 || stopDist <= 0) return 0;
   double lots = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0 / (stopDist / ts * tv);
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

void Open(bool buyUsd, string tag)
  {
   if(InpDirMode == 1) buyUsd = (MathRand() % 2) == 0;
   bool buyPair = usdBase ? buyUsd : !buyUsd;
   double atr[]; ArraySetAsSeries(atr, true);
   if(CopyBuffer(atrH, 0, 1, 1, atr) < 1 || atr[0] <= 0) return;
   double dist = InpStopATR * atr[0], lots = Lots(dist);
   if(lots <= 0) return;
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(buyPair) trade.Buy(lots, _Symbol, ask, NormalizeDouble(ask - dist, dg), 0, tag);
   else        trade.Sell(lots, _Symbol, bid, NormalizeDouble(bid + dist, dg), 0, tag);
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(50);
   atrH = iATR(_Symbol, PERIOD_H1, 14); usdBase = StringSubstr(_Symbol, 0, 3) == "USD"; MathSrand(InpSeed);
   return atrH == INVALID_HANDLE ? INIT_FAILED : INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime utc = TimeCurrent(); MqlDateTime l; TimeToStruct(utc + (UkDst(utc) ? 3600 : 0), l);
   if(l.day_of_week == 0 || l.day_of_week == 6) { if(HasPosition()) CloseAll(); return; }
   int m = l.hour * 60 + l.min, today = l.year * 10000 + l.mon * 100 + l.day;
   bool inPre = InpPre && m >= InpPreStart && m < InpPreEnd, inPost = InpPost && m >= InpPostStart && m < InpPostEnd;
   if(HasPosition())
     {
      bool isPre = false;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
         if(PositionGetSymbol(i) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) isPre = StringFind(PositionGetString(POSITION_COMMENT), "PRE") == 0;
      if((isPre && !inPre) || (!isPre && !inPost)) CloseAll();
      if(HasPosition()) return;
     }
   if(inPre && lastPre != today && m < InpPreStart + 30) { lastPre = today; Open(true, "PRE"); return; }
   if(inPost && lastPost != today && m < InpPostStart + 30) { lastPost = today; Open(false, "POST"); }
  }
//+------------------------------------------------------------------+
