//+------------------------------------------------------------------+
//| Gold NightFollow B - live source (2026-12-29)                     |
//| = Gold NightFollow Research EA (stage B pick: reference 14:00 NY, |
//|   entry 02:00 NY, follow the move vs the reference, stop 1.5% of  |
//|   price, trail 1 daily ATR behind the best price once +0.5R,      |
//|   close 14:00 NY). Owner 2026-12-29: replaces XAU RSI VWAP and    |
//|   US100 Selective ORB V3 in Current 12 / Steady 12 / Best Plus 16.|
//| Live edits (tester with InpServerUtcOffsetHours=0 on a UTC symbol |
//| = the research EA trade for trade; only the lot size differs):    |
//|  (1) broker clock: server offset live = TimeTradeServer-TimeGMT,  |
//|      tester = InpServerUtcOffsetHours; NY = UTC-4 (US DST) / -5.  |
//|  (2) size = InpRiskPercent of the balance to the 1.5% stop        |
//|      (research: fixed 0.1 lot).                                   |
//|  (3) restart-safe (live only): reference price rebuilt from the   |
//|      14:00 NY M1 bar, one entry per NY day (deal history), a      |
//|      position still open after 14:00 NY is closed, initial stop   |
//|      distance / daily ATR / best price rebuilt from the position. |
//|  (4) refused entry retried every 5 s inside the 5-minute window.  |
//+------------------------------------------------------------------+
#property copyright "Calyx research"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input int    InpRefMin      = 840;    // 14:00 New York: reference price + close
input int    InpEntryMin    = 120;    // 02:00 New York: compare + enter
input double InpStopPct     = 1.5;    // stop = % of entry price
input int    InpLateMin     = 5;      // entry / close window, minutes
input double InpTrailATR    = 1.0;    // trail this many daily ATRs behind the best price (daily ATR = mean NY-day high-low of the previous 14 NY weekdays)
input double InpTrailStartR = 0.5;    // trail starts once the best price is this many stop distances in profit
input int    InpRiskMode    = 1;      // 0 = fixed money, 1 = % of balance
input double InpRiskMoney   = 500.0;
input double InpRiskPercent = 0.5;
input int    InpServerUtcOffsetHours = 0;   // tester only; live uses the broker clock
input long   InpMagic       = 26122802;
input bool   InpAdaptivePortfolioControls = false;   // unused, kept for the installer preset checks

CTrade T;
double g_best=0, g_dist=0, g_atr=0, g_open=0, g_ref=0;
ulong  g_ticket=0;
int    g_refDay=-1, g_entDay=-1, g_closeDay=-1;
datetime g_lastTry=0;

bool Live(){ return !(bool)MQLInfoInteger(MQL_TESTER); }
int SrvOff()
  {
   if(!Live()) return InpServerUtcOffsetHours*3600;
   datetime s=TimeTradeServer(), u=TimeGMT(); if(s<=0 || u<=0) return InpServerUtcOffsetHours*3600;
   return (int)MathRound((double)(s-u)/1800.0)*1800;
  }
int NthSunday(int y,int m,int n){ MqlDateTime d; d.year=y; d.mon=m; d.day=1; d.hour=0; d.min=0; d.sec=0; datetime t=StructToTime(d); TimeToStruct(t,d); int first=1+(7-d.day_of_week)%7; return first+7*(n-1); }
datetime At(int y,int m,int d,int h){ MqlDateTime s; s.year=y; s.mon=m; s.day=d; s.hour=h; s.min=0; s.sec=0; return StructToTime(s); }
int NyOff(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); return (utc>=At(s.year,3,NthSunday(s.year,3,2),7) && utc<At(s.year,11,NthSunday(s.year,11,1),6)) ? -4*3600 : -5*3600; }
datetime ToNy(datetime srv){ datetime u=srv-SrvOff(); return u+NyOff(u); }          // server time -> New York wall clock
datetime NyToSrv(datetime ny){ datetime u=ny+5*3600; u=ny-NyOff(u); return u+SrvOff(); }   // New York wall clock -> server time

bool PosSelect(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk>0 && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk>0 && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) T.PositionClose(tk); } }

double DailyATR(datetime now)   // mean NY-day range of the previous 14 NY weekdays with data
  {
   MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,now-30*86400,now,r); if(n<=0) return 0;
   int today=(int)(ToNy(now)/86400); int cur=-1; double hi=0, lo=0, rng[]; int k=0;
   for(int i=0;i<n;i++)
     {
      datetime ny=ToNy(r[i].time); int d=(int)(ny/86400); if(d>=today) break; MqlDateTime s; TimeToStruct(ny,s); if(s.day_of_week==0||s.day_of_week==6) continue;
      if(d!=cur){ if(cur>=0){ ArrayResize(rng,k+1); rng[k++]=hi-lo; } cur=d; hi=r[i].high; lo=r[i].low; } else { hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); }
     }
   if(cur>=0){ ArrayResize(rng,k+1); rng[k++]=hi-lo; }
   if(k<14) return 0; double sum=0; for(int i=k-14;i<k;i++) sum+=rng[i]; return sum/14;
  }

double Lots(bool buy,double entry,double sl)
  {
   double risk = InpRiskMode==1 ? AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0 : InpRiskMoney;
   double pl=0.0; if(!OrderCalcProfit(buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,1.0,entry,sl,pl) || pl>=0.0) return 0.0;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), vmin=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), vmax=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double v=MathFloor(risk/(-pl)/step+1e-9)*step;
   if(v<vmin) v=vmin;
   if(v>vmax) v=vmax;
   return NormalizeDouble(v,2);
  }

bool EnteredToday(int day)   // (3) one entry per NY day, also after a restart
  {
   if(!HistorySelect(TimeCurrent()-3*86400,TimeCurrent()+60)) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic || HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol || HistoryDealGetInteger(d,DEAL_ENTRY)!=DEAL_ENTRY_IN) continue;
      if((int)(ToNy((datetime)HistoryDealGetInteger(d,DEAL_TIME))/86400)==day) return true;
     }
   return false;
  }

bool RefFromBars(int day)   // (3) reference = bid of the first M1 bar in the 14:00 NY window of the previous NY weekday
  {
   for(int back=1;back<=5;back++)
     {
      int d=day-back; MqlDateTime s; TimeToStruct((datetime)((long)d*86400),s); if(s.day_of_week==0||s.day_of_week==6) continue;
      datetime a=NyToSrv((datetime)((long)d*86400+InpRefMin*60)); MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,a,a+InpLateMin*60-1,r);
      if(n<=0) return false;
      g_ref=r[0].open; g_refDay=d; return true;
     }
   return false;
  }

void Trail()
  {
   if(InpTrailATR<=0 || !PosSelect()) { g_ticket=0; return; }
   ulong tk=(ulong)PositionGetInteger(POSITION_TICKET); bool lg=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;
   double px=lg?SymbolInfoDouble(_Symbol,SYMBOL_BID):SymbolInfoDouble(_Symbol,SYMBOL_ASK), sl=PositionGetDouble(POSITION_SL);
   if(tk!=g_ticket)
     {   // new position, or (3) an EA restart: initial distance = 1.5% of the open price, ATR and best price rebuilt
      g_ticket=tk; g_open=PositionGetDouble(POSITION_PRICE_OPEN); g_dist=Live() ? g_open*InpStopPct/100.0 : MathAbs(g_open-sl); g_best=px;   // tester: as the research EA (stop not moved yet)
      datetime ot=(datetime)PositionGetInteger(POSITION_TIME);
      if(g_atr<=0 || Live()) g_atr=DailyATR(ot);
      if(Live()){ MqlRates r[]; int n=CopyRates(_Symbol,PERIOD_M1,ot,TimeCurrent(),r); double spr=SymbolInfoDouble(_Symbol,SYMBOL_ASK)-SymbolInfoDouble(_Symbol,SYMBOL_BID);
         for(int i=0;i<n;i++) g_best = lg ? MathMax(g_best,r[i].high) : MathMin(g_best,r[i].low+spr); }
     }
   g_best = lg ? MathMax(g_best,px) : MathMin(g_best,px);
   if(g_atr<=0 || (lg ? g_best<g_open+InpTrailStartR*g_dist : g_best>g_open-InpTrailStartR*g_dist)) return;
   double ns=NormalizeDouble(lg ? g_best-InpTrailATR*g_atr : g_best+InpTrailATR*g_atr,_Digits);
   if((lg && ns>sl+_Point) || (!lg && ns<sl-_Point)) T.PositionModify(tk,ns,0);
  }

int OnInit()
  {
   if(InpStopPct<=0 || (InpRiskMode==1 && InpRiskPercent<=0) || (InpRiskMode==0 && InpRiskMoney<=0)) return INIT_PARAMETERS_INCORRECT;
   T.SetExpertMagicNumber(InpMagic); T.SetDeviationInPoints(50); return INIT_SUCCEEDED;
  }

void OnTick()
  {
   Trail();
   datetime now=TimeCurrent(); datetime ny=ToNy(now); MqlDateTime s; TimeToStruct(ny,s); if(s.day_of_week==0||s.day_of_week==6) return;
   int day=(int)(ny/86400); int m=s.hour*60+s.min; double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   if(m>=InpRefMin && m<InpRefMin+InpLateMin && g_closeDay!=day){ g_closeDay=day; CloseAll(); g_ref=bid; g_refDay=day; }
   if(Live() && m>=InpRefMin+InpLateMin && PosSelect() && (int)(ToNy((datetime)PositionGetInteger(POSITION_TIME))/86400)==day) CloseAll();   // (3) missed the 14:00 NY close
   if(m>=InpEntryMin && m<InpEntryMin+InpLateMin && g_entDay!=day)
     {
      if(Live() && g_lastTry>0 && now-g_lastTry<5) return;
      if(Live() && (g_ref<=0 || g_refDay>=day || g_refDay<day-5) && !RefFromBars(day)) return;
      if(g_ref<=0 || g_refDay>=day || PosSelect() || (Live() && EnteredToday(day))){ g_entDay=day; return; }
      g_lastTry=now; bool ok=false;
      if(bid>g_ref){ double sl=NormalizeDouble(ask*(1-InpStopPct/100),_Digits), v=Lots(true,ask,sl); ok=(v>0 && T.Buy(v,_Symbol,ask,sl,0,"NightFollow buy")); }
      else if(bid<g_ref){ double sl=NormalizeDouble(bid*(1+InpStopPct/100),_Digits), v=Lots(false,bid,sl); ok=(v>0 && T.Sell(v,_Symbol,bid,sl,0,"NightFollow sell")); }
      else ok=true;
      uint rc=T.ResultRetcode();
      if(ok && (rc==TRADE_RETCODE_DONE || rc==TRADE_RETCODE_DONE_PARTIAL || rc==TRADE_RETCODE_PLACED || bid==g_ref)){ g_entDay=day; g_atr=DailyATR(now); g_ticket=0; }
      else if(!Live()) g_entDay=day;   // tester: one attempt, as the research EA
     }
  }
