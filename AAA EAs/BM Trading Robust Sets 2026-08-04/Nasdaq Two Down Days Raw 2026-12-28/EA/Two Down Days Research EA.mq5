// Nasdaq "Two Down Days" raw research EA (RULES.md, frozen 2026-12-28). RESEARCH ONLY. Never attach to a live chart.
// 15:55 NY decision: close = bid. Two down closes in a row -> buy; exit at the decision of the InpHoldDays-th trading day after entry.
#property strict
#include <Trade/Trade.mqh>

input int    InpDownDays = 2;
input int    InpHoldDays = 3;
input int    InpDecisionMinuteNY = 955;   // 15:55 NY
input double InpNotionalUSD = 100000.0;
input double InpRandomProb = 0.0;          // >0: control, random entry on flat decision days with this probability (1 = every flat day)
input int    InpSeed = 1;
input int    InpServerUtcOffsetHours = 0;  // custom symbol / tester clock = UTC
input long   InpMagic = 26122801;

CTrade trade;
int    doneDay = -1, dayIdx = 0, entryIdx = -1;
double closes[];
long   nFlatDays = 0, nEntries = 0, nExits = 0, nSkips = 0;

datetime NthSunday(int year, int month, int n) { MqlDateTime t = {}; t.year = year; t.mon = month; t.day = 1; datetime x = StructToTime(t); MqlDateTime d; TimeToStruct(x, d); return x + (datetime)((((7 - d.day_of_week) % 7) + 7 * (n - 1)) * 86400); }
int NyOffset(datetime utc) { MqlDateTime d; TimeToStruct(utc, d); datetime on = NthSunday(d.year, 3, 2) + 7 * 3600, off = NthSunday(d.year, 11, 1) + 6 * 3600; return (utc >= on && utc < off) ? -4 * 3600 : -5 * 3600; }

bool InPosition(ulong &tk)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong t = PositionGetTicket(i); if(t && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { tk = t; return true; } }
   return false;
  }

int OnInit()
  {
   if(InpDownDays < 1 || InpHoldDays < 1 || InpNotionalUSD <= 0) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber((ulong)InpMagic); trade.SetDeviationInPoints(100000); trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("TDD_SPEC down=%d hold=%d minute=%d notional=%.0f random=%.4f seed=%d", InpDownDays, InpHoldDays, InpDecisionMinuteNY, InpNotionalUSD, InpRandomProb, InpSeed);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r) { PrintFormat("TDD_COUNTS decision_days=%d flat_days=%I64d entries=%I64d exits=%I64d skips=%I64d", dayIdx, nFlatDays, nEntries, nExits, nSkips); }

bool Signal()
  {
   int n = ArraySize(closes); if(n < InpDownDays + 1) return false;
   for(int k = 0; k < InpDownDays; k++) if(!(closes[n - 1 - k] < closes[n - 2 - k])) return false;
   return true;
  }

void OnTick()
  {
   datetime now = TimeCurrent(); datetime utc = now - InpServerUtcOffsetHours * 3600; datetime ny = utc + NyOffset(utc); MqlDateTime d; TimeToStruct(ny, d);
   if(d.day_of_week < 1 || d.day_of_week > 5) return;
   int m = d.hour * 60 + d.min; if(m < InpDecisionMinuteNY || m >= 16 * 60) return;
   int day = (int)(ny / 86400); if(day == doneDay) return;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID); if(bid <= 0) return;
   ulong tk = 0; bool in = InPosition(tk);
   if(in && dayIdx + 1 - entryIdx >= InpHoldDays)
     {
      if(!(trade.PositionClose(tk) && !InPosition(tk))) return;   // retry next tick until 16:00
      nExits++; in = false; PrintFormat("TDD_EXIT held=%d", dayIdx + 1 - entryIdx);
     }
   doneDay = day; dayIdx++; int n = ArraySize(closes); ArrayResize(closes, n + 1); closes[n] = bid;
   if(n + 1 > 50) { ArrayRemove(closes, 0, 1); }
   if(in) return;
   nFlatDays++;
   bool go = (InpRandomProb > 0 ? (MathRand() / 32768.0) < InpRandomProb : Signal());
   if(!go) return;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double lots = MathFloor(InpNotionalUSD / (ask * cs) / st + 1e-9) * st; lots = MathMin(lots, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   if(lots < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN)) { nSkips++; return; }
   if(trade.Buy(lots, _Symbol, 0, 0, 0, "TDD") && trade.ResultRetcode() == TRADE_RETCODE_DONE) { nEntries++; entryIdx = dayIdx; PrintFormat("TDD_ENTRY lots=%.2f", lots); }
   else { nSkips++; PrintFormat("TDD_ENTRY_FAILED %d", trade.ResultRetcode()); }
  }
