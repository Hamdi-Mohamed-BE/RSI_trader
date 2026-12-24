// Calyx research: Algovibes CRT gold leads (9 AM sweep / 6 PM Asia open) raw test - RULES.md frozen 2026-12-22. RESEARCH ONLY - never attach to a live chart.
#property version "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpSetup = 0;                  // 0 = 9 AM sweep (1h), 1 = 6 PM Asia open (4h)
input bool   InpUseFilter = true;           // VWAP (setup 0) / FVG (setup 1)
input double InpRiskPercent = 1.0;
input int    InpSideMode = 0;               // 0 normal, 3 random side (control)
input int    InpSeed = 1;
input int    InpServerUtcOffsetHours = 0;
input long   InpMagic = 26122216;

CTrade g_trade; long g_day = -1; bool g_traded = false; datetime g_lastBar = 0;

datetime MakeUtc(const int y, const int m, const int d, const int h) { MqlDateTime v; ZeroMemory(v); v.year = y; v.mon = m; v.day = d; v.hour = h; return StructToTime(v); }
int NthSunday(const int y, const int m, const int n) { MqlDateTime f; TimeToStruct(MakeUtc(y, m, 1, 0), f); return 1 + ((7 - f.day_of_week) % 7) + (n - 1) * 7; }
int NYOffset(const datetime utc) { MqlDateTime p; TimeToStruct(utc, p); datetime a = MakeUtc(p.year, 3, NthSunday(p.year, 3, 2), 7), b = MakeUtc(p.year, 11, NthSunday(p.year, 11, 1), 6); return (utc >= a && utc < b ? -4 : -5); }
datetime ToNY(const datetime server) { datetime utc = server - InpServerUtcOffsetHours * 3600; return utc + NYOffset(utc) * 3600; }

bool HasPosition(ulong &t) { for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong k = PositionGetTicket(i); if(k > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) { t = k; return true; } } return false; }
double Lots(const double dist)
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || dist <= 0) return 0.0;
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0, perLot = dist / ts * tv;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = MathFloor((risk / perLot + 1e-9) / st) * st; v = MathMin(v, mx); return (v < mn ? 0.0 : v);
  }
int OnInit() { g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(50); g_trade.SetTypeFillingBySymbol(_Symbol); MathSrand(InpSeed); PrintFormat("CRT_SPEC setup=%d filter=%d side=%d", InpSetup, InpUseFilter, InpSideMode); return INIT_SUCCEEDED; }

// NY-minute windows (minutes since NY midnight; Asia C2/C3 cross midnight -> handled with a session day that starts at 12:00 NY)
void Windows(int &c1s, int &c2s, int &c2e, int &c3e)
  {
   if(InpSetup == 0) { c1s = 480; c2s = 540; c2e = 600; c3e = 660; }
   else { c1s = 840; c2s = 1080; c2e = 1320; c3e = 1560; }   // 14:00, 18:00, 22:00, 02:00(+1)
  }

void OnTick()
  {
   datetime srv = TimeCurrent(); datetime ny = ToNY(srv); int off = (int)(srv - ny);
   datetime sess = ny - (InpSetup == 1 ? 12 * 3600 : 0);  // Asia: session day starts 12:00 NY so its windows stay in one day
   MqlDateTime sd; TimeToStruct(sess, sd); long day = (long)(sess / 86400);
   int c1s, c2s, c2e, c3e; Windows(c1s, c2s, c2e, c3e);
   int mins = (int)((ny - (datetime)(day * 86400)) / 60);   // minutes since 00:00 NY of the session day (can exceed 1440)
   if(day != g_day) { g_day = day; g_traded = false; }
   ulong pt = 0; bool has = HasPosition(pt);
   if(has) { if(mins >= c3e) g_trade.PositionClose(pt); return; }
   if(g_traded || mins < c2s || mins >= c2e) return;
   ENUM_TIMEFRAMES tf = (InpSetup == 0 ? PERIOD_M1 : PERIOD_M3);
   datetime bt = iTime(_Symbol, tf, 0); if(bt == g_lastBar) return; g_lastBar = bt;
   int sdw = sd.day_of_week;                            // session-day weekday (Asia 18:00 Sunday = session Sunday)
   if(InpSetup == 0 && (sdw == 0 || sdw == 6)) return;
   if(InpSetup == 1 && (sdw == 5 || sdw == 6)) return;  // Friday 18:00 and Saturday: no market
   datetime base = (datetime)(day * 86400);             // 00:00 NY of the session day
   MqlRates r1[]; int n1 = CopyRates(_Symbol, PERIOD_M1, base + c1s * 60 + off, base + c2s * 60 + off - 1, r1);
   if(n1 < 20) return;
   double h1 = r1[0].high, l1 = r1[0].low; for(int i = 1; i < n1; i++) { h1 = MathMax(h1, r1[i].high); l1 = MathMin(l1, r1[i].low); }
   MqlRates r[]; int n = CopyRates(_Symbol, tf, base + c2s * 60 + off, srv, r);   // C2 bars so far (last = forming bar)
   if(n < 4) return; int last = n - 2;                  // last completed bar
   // sweep detection on completed bars
   int sweepUp = -1, sweepDn = -1;
   for(int i = 0; i <= last; i++) { if(sweepUp < 0 && r[i].high > h1) sweepUp = i; if(sweepDn < 0 && r[i].low < l1) sweepDn = i; }
   if(sweepUp >= 0 && sweepDn >= 0) { g_traded = true; return; }   // both sides swept: setup void
   int dir = 0, s0 = -1; if(sweepUp >= 0) { dir = -1; s0 = sweepUp; } else if(sweepDn >= 0) { dir = 1; s0 = sweepDn; }
   if(dir == 0) return;
   double ext = (dir < 0 ? r[s0].high : r[s0].low); for(int i = s0; i <= last; i++) ext = (dir < 0 ? MathMax(ext, r[i].high) : MathMin(ext, r[i].low));
   // most recent confirmed 1-1 swing after the sweep began (needs bar j+1 completed and j+1 < last)
   double lvl = 0; bool got = false;
   for(int j = last - 1; j > s0; j--)
     {
      if(dir < 0 && r[j].low < r[j - 1].low && r[j].low < r[j + 1].low) { lvl = r[j].low; got = true; break; }
      if(dir > 0 && r[j].high > r[j - 1].high && r[j].high > r[j + 1].high) { lvl = r[j].high; got = true; break; }
     }
   if(!got) return;
   double cl = r[last].close;
   bool brk = (dir < 0 ? (cl < lvl && r[last - 1].close >= lvl) : (cl > lvl && r[last - 1].close <= lvl));
   if(!brk || cl >= h1 || cl <= l1) return;
   if(InpUseFilter)
     {
      if(InpSetup == 0)
        {
         MqlRates v[]; int nv = CopyRates(_Symbol, PERIOD_M1, base - 360 * 60 + off, r[last].time + 59, v);   // 18:00 NY previous evening
         double pv = 0, vv = 0; for(int i = 0; i < nv; i++) { double tp = (v[i].high + v[i].low + v[i].close) / 3.0; pv += tp * (double)v[i].tick_volume; vv += (double)v[i].tick_volume; }
         if(vv <= 0) return; double vw = pv / vv;
         if((dir < 0 && cl >= vw) || (dir > 0 && cl <= vw)) return;
        }
      else
        {
         bool fvg = false; for(int i = MathMax(s0 + 2, 2); i <= last; i++) { if(dir < 0 && r[i].high < r[i - 2].low) fvg = true; if(dir > 0 && r[i].low > r[i - 2].high) fvg = true; }
         if(!fvg) return;
        }
     }
   int side = dir; if(InpSideMode == 3) side = (MathRand() % 2 == 0 ? 1 : -1);
   MqlTick k; if(!SymbolInfoTick(_Symbol, k)) return;
   double px = (side > 0 ? k.ask : k.bid), sl, tp;
   if(side == dir) { sl = ext; tp = (dir < 0 ? l1 : h1); }
   else { double d0 = MathAbs(ext - (dir > 0 ? k.ask : k.bid)), t0 = MathAbs((dir < 0 ? l1 : h1) - (dir > 0 ? k.ask : k.bid)); sl = px - side * d0; tp = px + side * t0; }
   double dist = MathAbs(px - sl); if(dist <= 0 || side * (tp - px) <= 0 || side * (px - sl) <= 0) { g_traded = true; return; }
   double lots = Lots(dist); g_traded = true; if(lots <= 0) { PrintFormat("CRT_SKIP lots dist=%.2f", dist); return; }
   bool ok = (side > 0 ? g_trade.Buy(lots, _Symbol, 0, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), "CRT") : g_trade.Sell(lots, _Symbol, 0, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), "CRT"));
   PrintFormat("CRT_ENTRY dir=%d side=%d c1=%.2f-%.2f ext=%.2f lvl=%.2f px=%.2f sl=%.2f tp=%.2f lots=%.2f ok=%d", dir, side, l1, h1, ext, lvl, px, sl, tp, lots, ok);
  }
