// Nasdaq "Riptide" IBS v1.10 (Nasdaq IBS Optimization 2026-12-03/PLAN.md). v1.00 + InpFullRange / InpProfitExit / InpSkipFriday; defaults = v1.00. RESEARCH ONLY. Never attach to a live chart.
// 15:55 NY: score = (bid - session low) / (session high - session low) over 09:30 NY -> now. Flat & score <= entry -> buy; long & score >= exit -> sell.
#property strict
#include <Trade/Trade.mqh>

input double InpEntryIBS = 0.20;
input double InpExitIBS = 0.80;
input int    InpDecisionMinuteNY = 955;   // 15:55 NY = 15*60+55
input double InpNotionalPct = 100.0;
input double InpRandomProb = 0.0;         // >0: control, random entry on flat decision days with this probability (exit unchanged)
input int    InpSeed = 1;
input long   InpMagic = 26120302;
input bool   InpFullRange = false;        // true: day range from 18:00 NY of the previous evening (CFD day), else 09:30 NY
input bool   InpProfitExit = false;       // true: also exit at the decision when bid > position open price
input bool   InpSkipFriday = false;       // true: no new entries on NY Fridays

CTrade trade;
int    doneDay = -1;
long   nFlatDays = 0, nEntries = 0, nExits = 0, nSkips = 0;

datetime NthSunday(int year, int month, int n) { MqlDateTime t = {}; t.year = year; t.mon = month; t.day = 1; datetime x = StructToTime(t); MqlDateTime d; TimeToStruct(x, d); return x + (datetime)((((7 - d.day_of_week) % 7) + 7 * (n - 1)) * 86400); }
int NyOffset(datetime utc) { MqlDateTime d; TimeToStruct(utc, d); datetime on = NthSunday(d.year, 3, 2) + 7 * 3600, off = NthSunday(d.year, 11, 1) + 6 * 3600; return (utc >= on && utc < off) ? -4 * 3600 : -5 * 3600; }
// Exness tester server time = UTC.

bool InPosition(ulong &tk)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong t = PositionGetTicket(i); if(t && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { tk = t; return true; } }
   return false;
  }

bool Score(datetime now, double &score)
  {
   int off = NyOffset(now); datetime ny = now + off; datetime open_ny = InpFullRange ? ny - (ny % 86400) - 6 * 3600 : ny - (ny % 86400) + 9 * 3600 + 30 * 60; datetime open_srv = open_ny - off;
   MqlRates r[]; int n = CopyRates(_Symbol, PERIOD_M1, open_srv, now, r); if(n < 60) return false;
   double hi = -DBL_MAX, lo = DBL_MAX;
   for(int i = 0; i < n; i++) { if(r[i].time < open_srv) continue; hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID); if(bid <= 0 || hi <= lo) return false;
   hi = MathMax(hi, bid); lo = MathMin(lo, bid); score = (bid - lo) / (hi - lo); return true;
  }

int OnInit()
  {
   if(InpEntryIBS < 0 || InpExitIBS > 1 || InpNotionalPct <= 0) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber((ulong)InpMagic); trade.SetDeviationInPoints(100000); trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed);
   PrintFormat("RIPTIDE_SPEC v1.10 entry=%.2f exit=%.2f minute=%d notional=%.1f random=%.4f seed=%d full=%d profit=%d skipfri=%d", InpEntryIBS, InpExitIBS, InpDecisionMinuteNY, InpNotionalPct, InpRandomProb, InpSeed, InpFullRange, InpProfitExit, InpSkipFriday);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r) { PrintFormat("RIPTIDE_COUNTS flat_days=%I64d entries=%I64d exits=%I64d skips=%I64d", nFlatDays, nEntries, nExits, nSkips); }

void OnTick()
  {
   datetime now = TimeCurrent(); datetime ny = now + NyOffset(now); MqlDateTime d; TimeToStruct(ny, d);
   if(d.day_of_week < 1 || d.day_of_week > 5) return;
   int m = d.hour * 60 + d.min; if(m < InpDecisionMinuteNY || m >= 16 * 60) return;
   int day = (int)(ny / 86400); if(day == doneDay) return;
   double s; if(!Score(now, s)) return;
   ulong tk = 0; bool in = InPosition(tk);
   if(in)
     {
      bool ex = s >= InpExitIBS;
      if(InpProfitExit && PositionSelectByTicket(tk) && SymbolInfoDouble(_Symbol, SYMBOL_BID) > PositionGetDouble(POSITION_PRICE_OPEN)) ex = true;
      if(ex) { if(trade.PositionClose(tk) && !InPosition(tk)) { nExits++; doneDay = day; PrintFormat("RIPTIDE_EXIT score=%.3f", s); } return; }   // retried each tick until 16:00
      doneDay = day; return;
     }
   if(InpSkipFriday && d.day_of_week == 5) { doneDay = day; return; }
   nFlatDays++;
   bool go = (InpRandomProb > 0 ? (MathRand() / 32768.0) < InpRandomProb : s <= InpEntryIBS);
   if(!go) { doneDay = day; return; }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double lots = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpNotionalPct / 100.0 / (ask * cs) / st + 1e-9) * st; lots = MathMin(lots, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   if(lots < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN)) { nSkips++; doneDay = day; return; }
   if(trade.Buy(lots, _Symbol, 0, 0, 0, "RIPTIDE") && trade.ResultRetcode() == TRADE_RETCODE_DONE) { nEntries++; doneDay = day; PrintFormat("RIPTIDE_ENTRY score=%.3f lots=%.2f", s, lots); }
   else nFlatDays--;   // retry next tick (counted once)
  }
