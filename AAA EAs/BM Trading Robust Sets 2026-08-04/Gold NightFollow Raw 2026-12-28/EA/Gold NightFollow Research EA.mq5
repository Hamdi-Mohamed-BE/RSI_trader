// Calyx 2026-12-28 Gold NightFollow raw research EA (RULES.md). Server clock = UTC (custom .ftm2 / .d21 symbols).
#property strict
#include <Trade/Trade.mqh>
input int    InpRefMin=960;      // 16:00 New York: reference price + close
input int    InpEntryMin=480;    // 08:00 New York: compare + enter
input double InpStopPct=1.0;     // stop = % of entry price
input double InpLots=0.1;
input int    InpLateMin=5;
input double InpTrailR=0;       // 2026-12-28 optimisation check: trailing stop this many stop distances behind the best price since entry (0 = off = raw)
input double InpTrailATR=0;      // 2026-12-28 stage B: trailing stop this many daily ATRs behind the best price (daily ATR = mean high-low of the previous 14 New York weekdays; 0 = off)
input double InpTrailStartR=0;   // trail starts once the best price is this many stop distances in profit (stage B: 0.5)
input long   InpMagic=26122802;
CTrade T; double g_best=0, g_dist=0, g_atr=0, g_open=0; double g_ref=0; int g_refDay=-1, g_entDay=-1, g_closeDay=-1;
int NthSunday(int y,int m,int n){ MqlDateTime d; d.year=y; d.mon=m; d.day=1; d.hour=0; d.min=0; d.sec=0; datetime t=StructToTime(d); TimeToStruct(t,d); int first=1+(7-d.day_of_week)%7; return first+7*(n-1); }
datetime At(int y,int m,int d,int h){ MqlDateTime s; s.year=y; s.mon=m; s.day=d; s.hour=h; s.min=0; s.sec=0; return StructToTime(s); }
int NyOff(datetime utc){ MqlDateTime s; TimeToStruct(utc,s); return (utc>=At(s.year,3,NthSunday(s.year,3,2),7) && utc<At(s.year,11,NthSunday(s.year,11,1),6)) ? -4*3600 : -5*3600; }
bool HasPos(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) T.PositionClose(tk); } }
int OnInit(){ T.SetExpertMagicNumber(InpMagic); return INIT_SUCCEEDED; }
double DailyATR(){   // mean NY-day range of the previous 14 NY weekdays with data
   MqlRates r[]; datetime now=TimeCurrent(); int n=CopyRates(_Symbol,PERIOD_M1,now-30*86400,now,r); if(n<=0) return 0;
   int today=(int)((now+NyOff(now))/86400); int cur=-1; double hi=0, lo=0, rng[]; int k=0; ArrayResize(rng,0);
   for(int i=0;i<n;i++){ datetime ny=r[i].time+NyOff(r[i].time); int d=(int)(ny/86400); if(d>=today) break; MqlDateTime s; TimeToStruct(ny,s); if(s.day_of_week==0||s.day_of_week==6) continue;
      if(d!=cur){ if(cur>=0){ ArrayResize(rng,k+1); rng[k++]=hi-lo; } cur=d; hi=r[i].high; lo=r[i].low; } else { hi=MathMax(hi,r[i].high); lo=MathMin(lo,r[i].low); } }
   if(cur>=0){ ArrayResize(rng,k+1); rng[k++]=hi-lo; }
   if(k<14) return 0; double sum=0; for(int i=k-14;i<k;i++) sum+=rng[i]; return sum/14;
}
void Trail(){
   if(InpTrailR<=0 && InpTrailATR<=0) return;
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(!PositionSelectByTicket(tk) || PositionGetInteger(POSITION_MAGIC)!=InpMagic || PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      bool lg=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY; double px=lg?SymbolInfoDouble(_Symbol,SYMBOL_BID):SymbolInfoDouble(_Symbol,SYMBOL_ASK), sl=PositionGetDouble(POSITION_SL);
      if(g_dist<=0){ g_open=PositionGetDouble(POSITION_PRICE_OPEN); g_dist=MathAbs(g_open-sl); g_best=px; }
      g_best = lg ? MathMax(g_best,px) : MathMin(g_best,px); double ns;
      if(InpTrailATR>0){ if(g_atr<=0 || (lg ? g_best<g_open+InpTrailStartR*g_dist : g_best>g_open-InpTrailStartR*g_dist)) continue; ns=NormalizeDouble(lg ? g_best-InpTrailATR*g_atr : g_best+InpTrailATR*g_atr,_Digits); }
      else ns=NormalizeDouble(lg ? g_best-InpTrailR*g_dist : g_best+InpTrailR*g_dist,_Digits);
      if((lg && ns>sl+_Point) || (!lg && ns<sl-_Point)) T.PositionModify(tk,ns,0); }
}
void OnTick(){
   Trail();
   datetime now=TimeCurrent(); datetime ny=now+NyOff(now); MqlDateTime s; TimeToStruct(ny,s); if(s.day_of_week==0||s.day_of_week==6) return;
   int day=(int)(ny/86400); int m=s.hour*60+s.min; double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID), ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   if(m>=InpRefMin && m<InpRefMin+InpLateMin && g_closeDay!=day){ g_closeDay=day; CloseAll(); g_ref=bid; g_refDay=day; }
   if(m>=InpEntryMin && m<InpEntryMin+InpLateMin && g_entDay!=day){
      g_entDay=day; if(g_ref<=0 || g_refDay>=day || HasPos()) return; if(InpTrailATR>0) g_atr=DailyATR();
      if(bid>g_ref){ double sl=NormalizeDouble(ask*(1-InpStopPct/100),_Digits); T.Buy(InpLots,_Symbol,ask,sl,0,"NightFollow buy"); g_dist=0; }
      else if(bid<g_ref){ double sl=NormalizeDouble(bid*(1+InpStopPct/100),_Digits); T.Sell(InpLots,_Symbol,bid,sl,0,"NightFollow sell"); g_dist=0; }
   }
}
