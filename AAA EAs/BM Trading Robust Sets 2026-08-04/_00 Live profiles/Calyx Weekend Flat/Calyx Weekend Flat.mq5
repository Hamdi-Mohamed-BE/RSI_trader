#property strict
#property version   "1.20"
#property description "Calyx Weekend Flat (owner 2026-11-11): closes EA positions and deletes EA pending orders before every market break of 2 hours or more"
#property description "(weekends, broker session gaps) and before US / Christmas / New Year holiday closures. FTMO Standard / 1-Step FTMO Account rule. Never opens trades."
#include <Trade/Trade.mqh>

input bool   InpEnabled=true;
input int    InpLeadMinutes=30;            // go flat this many minutes before a break starts
input int    InpMinBreakMinutes=120;       // FTMO: breaks longer than 2 hours
input bool   InpHolidayRules=true;         // built-in US / Christmas / New Year rules (module docstring)
input int    InpHolidayFlatHourNY=12;      // holiday flat time, New York (12:00)
input string InpHolidayFile="CalyxHolidayFlat.csv"; // optional, MQL5\Files\Common: from_date,from_HH:MM(NY),to_date,to_HH:MM(NY),symbols(ALL or a;b;c substrings)
input bool   InpIncludeManual=false;       // also close manual trades (magic 0)
input bool   InpDeletePending=true;        // delete EA pending orders in the same window
input int    InpTimerSeconds=5;
input int    InpServerUtcOffsetHours=0;    // fallback only (tester without history); v1.20 reads the broker clock from its own weekend closes
input int    InpGapBlockMinutes=0;         // 2026-12-29 owner: FTMO "gap trading" - > 0 = mark every Market Watch symbol (global CGB_<symbol>) from this many minutes
                                           // before a >= 2 h close until it reopens; the Calyx FTMO guard (FTMOGapBlock=true) then refuses new entries. 0 = off (v1.00)
input bool   InpTestOpen=false;            // TESTER ONLY: opens 0.01 test positions so the closing logic can be audited

CTrade trade;
struct Window { datetime from; datetime to; int cls; string syms; bool eve; };   // cls bitmask 1 US index/metal, 2 FX, 4 other index; syms for file rules
Window g_hol[]; int g_hol_year=0; datetime g_last_report=0; long g_closed=0,g_deleted=0,g_failed=0;

//---------------------------------------------------------------- clocks
datetime NthDow(int y,int m,int dow,int n){MqlDateTime t={};t.year=y;t.mon=m;t.day=1;datetime x=StructToTime(t);MqlDateTime d;TimeToStruct(x,d);return x+(datetime)((((dow-d.day_of_week)+7)%7+7*(n-1))*86400);}
datetime LastDow(int y,int m,int dow){MqlDateTime t={};t.year=y+(m==12?1:0);t.mon=(m==12?1:m+1);t.day=1;datetime x=StructToTime(t)-86400;MqlDateTime d;TimeToStruct(x,d);return x-(datetime)(((d.day_of_week-dow)+7)%7*86400);}
bool NyDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);datetime on=NthDow(d.year,3,0,2)+7*3600,off=NthDow(d.year,11,0,1)+6*3600;return utc>=on&&utc<off;}
// New York wall clock (date at 00:00 + minutes) -> server time
datetime NyToServer(datetime nyDate,int minutes){datetime guess=nyDate+minutes*60+5*3600;int off=NyDst(guess)?4:5;datetime utc=nyDate+minutes*60+off*3600;return utc+SrvOffUtc(utc);}
datetime Ymd(int y,int m,int d){MqlDateTime t={};t.year=y;t.mon=m;t.day=d;return StructToTime(t);}
int Dow(datetime t){MqlDateTime d;TimeToStruct(t,d);return d.day_of_week;}
datetime Observed(datetime d){int w=Dow(d);return w==6?d-86400:(w==0?d+86400:d);}           // NYSE observance
datetime PrevWeekday(datetime d){datetime x=d-86400;while(Dow(x)==0||Dow(x)==6)x-=86400;return x;}
datetime NextWeekday(datetime d){datetime x=d+86400;while(Dow(x)==0||Dow(x)==6)x+=86400;return x;}
datetime Easter(int y){int a=y%19,b=y/100,c=y%100,d=b/4,e=b%4,f=(b+8)/25,g=(b-f+1)/3,h=(19*a+b-d-g+15)%30,i=c/4,k=c%4,l=(32+2*e+2*i-h-k)%7,m=(a+11*h+22*l)/451;int mon=(h+l-7*m+114)/31,day=((h+l-7*m+114)%31)+1;return Ymd(y,mon,day);}

//---------------------------------------------------------------- broker clock (v1.20, owner 2026-12-31: "find NY time dynamically, not from the PC clock")
// The server-UTC offset is read from the broker's own price history: FX / metal markets close every Friday at 17:00 New York. Each weekend gap in the H1
// history gives server - New York; over ~1.5 years of weekends the broker's DST scheme (none / US / EU) is the one that explains most weekends. PC clock only
// as a last fallback (logged), tester input when no history.
int g_clk_c=0,g_clk_mode=-1,g_clk_n=0,g_clk_hits=0; string g_clk_sym="",g_clk_src="none"; datetime g_clk_built=0;
bool EuDst(datetime utc){MqlDateTime d;TimeToStruct(utc,d);datetime on=LastDow(d.year,3,0)+3600,off=LastDow(d.year,10,0)+3600;return utc>=on&&utc<off;}
int ClkFlag(int mode,datetime utc){return mode==1?(NyDst(utc)?1:0):(mode==2?(EuDst(utc)?1:0):0);}
bool DetectClock(string sym){
   MqlRates r[]; ArraySetAsSeries(r,false); int got=CopyRates(sym,PERIOD_H1,0,12000,r); if(got<500) return false;
   int sk[],fu[],fe[]; int n=0;
   for(int i=1;i<got;i++){
      if((long)r[i].time-(long)r[i-1].time<30*3600) continue;
      long C=(long)r[i-1].time+3600;
      for(int o=-24;o<=28;o++){
         datetime w=(datetime)(C-(long)o*1800); MqlDateTime d; TimeToStruct(w,d);
         if(d.day_of_week!=5||d.hour!=17||d.min!=0) continue;
         datetime u=w+5*3600; int nyo=NyDst(u)?4:5; ArrayResize(sk,n+1); ArrayResize(fu,n+1); ArrayResize(fe,n+1);
         sk[n]=o*1800-nyo*3600; fu[n]=NyDst(u)?1:0; fe[n]=EuDst(u)?1:0; n++; break;
      }
   }
   if(n<8) return false;
   int bestMode=-1,bestC=0,bestHits=-1;
   for(int mode=0;mode<3;mode++) for(int i=0;i<n;i++){
      int base=sk[i]-(mode==1?fu[i]:(mode==2?fe[i]:0))*3600,hits=0;
      for(int j=0;j<n;j++) if(sk[j]-(mode==1?fu[j]:(mode==2?fe[j]:0))*3600==base) hits++;
      if(hits>bestHits){bestHits=hits;bestC=base;bestMode=mode;}
   }
   if(bestHits<(int)MathCeil(0.7*n)) return false;
   g_clk_c=bestC; g_clk_mode=bestMode; g_clk_n=n; g_clk_hits=bestHits; g_clk_sym=sym; g_clk_src="broker weekend closes"; return true;
}
void BuildClock(){
   g_clk_built=TimeTradeServer(); if(g_clk_built<=0) g_clk_built=TimeCurrent(); g_clk_mode=-1;
   // only FX and gold / silver close at 17:00 New York every Friday; index CFDs can close earlier (tester 2025: USTEC read 1 h off) -> never used
   for(int pass=0;pass<2&&g_clk_mode<0;pass++) for(int i=0;i<SymbolsTotal(true)&&g_clk_mode<0;i++){
      string sym=SymbolName(i,true),u=sym; StringToUpper(u); int c=SymClass(sym);
      if((pass==0&&c==2)||(pass==1&&(Has(u,"XAU")||Has(u,"XAG")||Has(u,"GOLD")))) DetectClock(sym);
   }
   if(g_clk_mode<0){g_clk_src=(bool)MQLInfoInteger(MQL_TESTER)?"tester input":"PC clock fallback";}
   string mn=g_clk_mode==1?"US DST":(g_clk_mode==2?"EU DST":"no DST");
   datetime srv=g_clk_built,utc=srv-SrvOffServer(srv),ny=utc-(NyDst(utc)?4:5)*3600;
   PrintFormat("CWF_CLOCK source=%s symbol=%s weekends=%d/%d scheme=%s server_minus_utc_h=%.1f server=%s new_york=%s",g_clk_src,g_clk_sym,g_clk_hits,g_clk_n,
               (g_clk_mode<0?"-":mn),SrvOffServer(srv)/3600.0,TimeToString(srv,TIME_DATE|TIME_MINUTES),TimeToString(ny,TIME_DATE|TIME_MINUTES));
}
int SrvOffUtc(datetime utc){
   if(g_clk_mode>=0) return g_clk_c+ClkFlag(g_clk_mode,utc)*3600;
   if((bool)MQLInfoInteger(MQL_TESTER)) return InpServerUtcOffsetHours*3600;
   datetime s=TimeTradeServer(),u=TimeGMT(); if(s<=0||u<=0) return InpServerUtcOffsetHours*3600;
   return (int)MathRound((double)(s-u)/1800.0)*1800;
}
int SrvOffServer(datetime srv){int o=SrvOffUtc(srv-g_clk_c);return SrvOffUtc(srv-o);}

void AddWin(datetime f,datetime t,int cls,string syms,bool eve=false){int n=ArraySize(g_hol);ArrayResize(g_hol,n+1);g_hol[n].from=f;g_hol[n].to=t;g_hol[n].cls=cls;g_hol[n].syms=syms;g_hol[n].eve=eve;}

void BuildHolidays(int year){
   ArrayResize(g_hol,0); g_hol_year=year; int fm=InpHolidayFlatHourNY*60;
   if(InpHolidayRules) for(int y=year-1;y<=year+1;y++){
      // early-halt holidays for US index / metal CFDs: flat at 12:00 NY on the day, back after the 18:00 NY reopen
      datetime list[7]; list[0]=NthDow(y,1,1,3); list[1]=NthDow(y,2,1,3); list[2]=LastDow(y,5,1); list[3]=Observed(Ymd(y,6,19)); list[4]=Observed(Ymd(y,7,4)); list[5]=NthDow(y,9,1,1); list[6]=NthDow(y,11,4,4);
      for(int i=0;i<7;i++) AddWin(NyToServer(list[i],fm),NyToServer(list[i],18*60+30),1,"");
      datetime tg=NthDow(y,11,4,4)+86400; AddWin(NyToServer(tg,fm),NyToServer(tg,23*60),1,"");          // day after Thanksgiving: early close, then the weekend
      datetime j3=Ymd(y,7,3); if(Dow(j3)>=1&&Dow(j3)<=4) AddWin(NyToServer(j3,fm),NyToServer(j3,18*60+30),1,"");   // July 3 early close
      // full closures. v1.20 (owner 2026-12-31): New Year's Eve and the day before Good Friday trade normal hours -> flat InpLeadMinutes before the BROKER's own
      // session end that day (symbol session table, server time); window "from" holds the 12:00 NY anchor and is resolved per symbol in HolidayWindow.
      // Christmas Eve is a real early close (CME 13:15 / 13:45 ET) -> stays at InpHolidayFlatHourNY. Back at the 18:00 NY reopen of the holiday.
      datetime gf=Easter(y)-2*86400; AddWin(NyToServer(PrevWeekday(gf),fm),NyToServer(NextWeekday(gf),0),1|4,"",true);
      datetime xm=Observed(Ymd(y,12,25)); AddWin(NyToServer(PrevWeekday(xm),fm),NyToServer(xm,18*60),1|2|4,"");
      datetime ny1=Observed(Ymd(y+1,1,1)); AddWin(NyToServer(PrevWeekday(ny1),fm),NyToServer(ny1,18*60),1|2|4,"",true);
   }
   if(InpHolidayFile!=""){
      int h=FileOpen(InpHolidayFile,FILE_READ|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
      if(h!=INVALID_HANDLE){
         while(!FileIsEnding(h)){
            string a=FileReadString(h),b=FileReadString(h),c=FileReadString(h),d=FileReadString(h),s=FileReadString(h);
            if(StringLen(a)<10||StringGetCharacter(a,0)=='#') continue;
            datetime fd=StringToTime(a),td=StringToTime(c); string bh[],dh[];
            if(StringSplit(b,':',bh)!=2||StringSplit(d,':',dh)!=2) continue;
            AddWin(NyToServer(fd,(int)StringToInteger(bh[0])*60+(int)StringToInteger(bh[1])),NyToServer(td,(int)StringToInteger(dh[0])*60+(int)StringToInteger(dh[1])),0,(s==""?"ALL":s));
         }
         FileClose(h);
      }
   }
}

//---------------------------------------------------------------- symbol classes
bool Has(string s,string k){return StringFind(s,k)>=0;}
int SymClass(string sym){
   string s=sym; StringToUpper(s);
   if(Has(s,"BTC")||Has(s,"ETH")||Has(s,"XRP")||Has(s,"SOL")||Has(s,"LTC")) return 0;                         // crypto: session gaps only
   if(Has(s,"XAU")||Has(s,"XAG")||Has(s,"GOLD")||Has(s,"SILVER")||Has(s,"XPT")||Has(s,"XPD")||Has(s,"OIL")||Has(s,"WTI")) return 1;
   if(Has(s,"US30")||Has(s,"US100")||Has(s,"USTEC")||Has(s,"NAS")||Has(s,"NDX")||Has(s,"US500")||Has(s,"SPX")||Has(s,"SP500")||Has(s,"DJ")||Has(s,"US2000")||Has(s,"RUS")) return 1;
   ENUM_SYMBOL_CALC_MODE m=(ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(sym,SYMBOL_TRADE_CALC_MODE);
   if(m==SYMBOL_CALC_MODE_FOREX||m==SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE) return 2;
   return 4;
}
// v1.20: flat time on a full-closure eve = the broker's own session end after the 12:00 NY anchor (server time) - InpLeadMinutes; 17:00 NY - lead if no table
datetime EveFlat(string sym,datetime anchor){
   long mf[],mt[]; int m=MergedSessions(sym,mf,mt);
   if(m>0){
      MqlDateTime dt; TimeToStruct(anchor,dt); datetime ws=anchor-(dt.day_of_week*86400+dt.hour*3600+dt.min*60+dt.sec); long w=(long)(anchor-ws);
      for(int pass=0;pass<2;pass++) for(int i=0;i<m;i++){
         long a=mf[i]+pass*604800,b=mt[i]+pass*604800,na=(i+1<m?mf[i+1]:mf[0]+604800)+pass*604800;
         if(w<b&&na-b>=50*60) return ws+(datetime)b-InpLeadMinutes*60;   // the daily close (break >= 50 min), not a short intraday halt
      }
   }
   return anchor+5*3600-InpLeadMinutes*60;
}
bool HolidayWindow(string sym,datetime t,datetime &until){
   int c=SymClass(sym); string s=sym; StringToUpper(s);
   for(int i=0;i<ArraySize(g_hol);i++){
      datetime f=g_hol[i].eve?EveFlat(sym,g_hol[i].from):g_hol[i].from;
      if(t<f||t>=g_hol[i].to) continue;
      if(g_hol[i].cls!=0){ if((g_hol[i].cls&c)!=0){until=g_hol[i].to;return true;} continue; }
      if(g_hol[i].syms=="ALL"&&c!=0){until=g_hol[i].to;return true;}
      string parts[]; int n=StringSplit(g_hol[i].syms,';',parts);
      for(int k=0;k<n;k++){string p=parts[k];StringToUpper(p);if(p!=""&&Has(s,p)){until=g_hol[i].to;return true;}}
   }
   return false;
}

//---------------------------------------------------------------- session gaps (server time)
// Returns true when t is inside [break start - lead, next session start) of a break >= InpMinBreakMinutes, or when the market is in such a break now.
bool SessionWindow(string sym,datetime t,datetime &breakStart){return SessionWindowLead(sym,t,breakStart,InpLeadMinutes);}
int MergedSessions(string sym,long &mf[],long &mt[]){

   long iv_from[],iv_to[]; ArrayResize(iv_from,0); ArrayResize(iv_to,0);
   for(int d=0;d<7;d++) for(uint k=0;k<10;k++){
      datetime f,e; if(!SymbolInfoSessionTrade(sym,(ENUM_DAY_OF_WEEK)d,k,f,e)) break;
      long a=(long)d*86400+(long)f,b=(long)d*86400+(long)e; if(e==0||(long)e>=86400) b=(long)d*86400+86400; if(b<=a) continue;
      int n=ArraySize(iv_from); ArrayResize(iv_from,n+1); ArrayResize(iv_to,n+1); iv_from[n]=a; iv_to[n]=b;
   }
   int n=ArraySize(iv_from); if(n==0) return 0;
   for(int i=0;i<n;i++) for(int j=i+1;j<n;j++) if(iv_from[j]<iv_from[i]){long x=iv_from[i];iv_from[i]=iv_from[j];iv_from[j]=x;x=iv_to[i];iv_to[i]=iv_to[j];iv_to[j]=x;}
   // merge contiguous pieces (a session over midnight is split by day)
   ArrayResize(mf,0); ArrayResize(mt,0);
   for(int i=0;i<n;i++){int m=ArraySize(mf); if(m>0&&iv_from[i]<=mt[m-1]+60){mt[m-1]=MathMax(mt[m-1],iv_to[i]);continue;} ArrayResize(mf,m+1);ArrayResize(mt,m+1);mf[m]=iv_from[i];mt[m]=iv_to[i];}
   int m=ArraySize(mf); if(m>1&&mf[0]==0&&mt[m-1]>=604800-60){mf[0]=mf[m-1]-604800;ArrayResize(mf,m-1);ArrayResize(mt,m-1);m--;}  // wraps over Saturday/Sunday midnight
   return m;
}
bool SessionWindowLead(string sym,datetime t,datetime &breakStart,int lead){
   long mf[],mt[]; int m=MergedSessions(sym,mf,mt); if(m==0) return false;
   MqlDateTime dt; TimeToStruct(t,dt); datetime weekStart=t-(dt.day_of_week*86400+dt.hour*3600+dt.min*60+dt.sec); long w=(long)(t-weekStart);
   for(int pass=0;pass<2;pass++) for(int i=0;i<m;i++){
      long a=mf[i]+pass*604800,b=mt[i]+pass*604800,na=(i+1<m?mf[i+1]:mf[0]+604800)+pass*604800; long gap=na-b;
      if(w>=a&&w<b){ if(gap>=InpMinBreakMinutes*60&&w>=b-lead*60){breakStart=weekStart+(datetime)b;return true;} return false; }
      if(w>=b&&w<na){ if(gap>=InpMinBreakMinutes*60){breakStart=weekStart+(datetime)b;return true;} return false; }
   }
   return false;
}

// Backstop (tester audit 2026-11-11): broker session tables are fixed in server time and can end Friday an hour after the real summer close.
// FX / metals / index CFDs close for the weekend at 17:00 New York in both seasons, so every non-crypto symbol is flat from Friday 17:00 NY - lead until Sunday 17:00 NY.
bool WeeklyNyWindow(string sym,datetime t){return WeeklyNyWindowLead(sym,t,InpLeadMinutes);}
bool WeeklyNyWindowLead(string sym,datetime t,int lead){
   if(SymClass(sym)==0) return false;
   datetime utc=t-SrvOffServer(t); datetime nyt=utc-(NyDst(utc)?4:5)*3600; MqlDateTime n; TimeToStruct(nyt,n); int m=n.hour*60+n.min;
   if(n.day_of_week==5) return m>=17*60-lead;
   if(n.day_of_week==6) return true;
   if(n.day_of_week==0) return m<17*60;
   return false;
}

bool FlatNow(string sym,datetime t,string &why){
   datetime x=0;
   if(WeeklyNyWindow(sym,t)){why="weekend (Friday 17:00 New York close)";return true;}
   if(SessionWindow(sym,t,x)){why="break at "+TimeToString(x,TIME_DATE|TIME_MINUTES)+" server";return true;}
   if(HolidayWindow(sym,t,x)){why="holiday window until "+TimeToString(x,TIME_DATE|TIME_MINUTES)+" server";return true;}
   return false;
}

// 2026-12-29 FTMO "gap trading": no new trades <= 2 h before a market closes for >= 2 h. Same windows as FlatNow, started InpGapBlockMinutes earlier
// (holidays: the built-in flat start - (InpGapBlockMinutes - InpLeadMinutes)). Marks are refreshed every sweep and expire on their own if this chart stops.
bool GapNow(string sym,datetime t){
   datetime x=0; int lead=MathMax(InpGapBlockMinutes,InpLeadMinutes);
   return WeeklyNyWindowLead(sym,t,lead)||SessionWindowLead(sym,t,x,lead)||HolidayWindow(sym,t+(lead-InpLeadMinutes)*60,x)||HolidayWindow(sym,t,x);
}
void MarkGaps(datetime t){
   if(InpGapBlockMinutes<=0) return;
   for(int i=SymbolsTotal(true)-1;i>=0;i--){
      string sym=SymbolName(i,true),k="CGB_"+sym; bool on=GapNow(sym,t),had=GlobalVariableCheck(k)&&GlobalVariableGet(k)>(double)t;
      if(on){GlobalVariableSet(k,(double)(t+3*InpTimerSeconds+30)); if(!had) PrintFormat("CWF_GAP_ON symbol=%s server=%s",sym,TimeToString(t,TIME_DATE|TIME_MINUTES));}
      else if(GlobalVariableCheck(k)){GlobalVariableDel(k); if(had) PrintFormat("CWF_GAP_OFF symbol=%s server=%s",sym,TimeToString(t,TIME_DATE|TIME_MINUTES));}
   }
}

//---------------------------------------------------------------- actions
void Sweep(){
   if(!InpEnabled) return;
   datetime t=TimeTradeServer(); if((bool)MQLInfoInteger(MQL_TESTER)||t<=0) t=TimeCurrent();
   if(g_clk_mode<0&&t-g_clk_built>=600){BuildClock();BuildHolidays(g_hol_year>0?g_hol_year:(int)(t/31557600)+1970);}   // retry until the history is loaded
   MqlDateTime d; TimeToStruct(t,d); if(d.year!=g_hol_year) BuildHolidays(d.year);
   MarkGaps(t);
   for(int i=PositionsTotal()-1;i>=0;i--){
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      long mg=PositionGetInteger(POSITION_MAGIC); if(mg==0&&!InpIncludeManual) continue;
      string sym=PositionGetString(POSITION_SYMBOL),why; if(!FlatNow(sym,t,why)) continue;
      if(trade.PositionClose(tk,1000)&&(trade.ResultRetcode()==TRADE_RETCODE_DONE||trade.ResultRetcode()==TRADE_RETCODE_PLACED)){g_closed++;PrintFormat("CWF_CLOSE ticket=%I64u symbol=%s magic=%I64d %s",tk,sym,mg,why);}
      else {g_failed++; if(t-g_last_report>300){g_last_report=t;PrintFormat("CWF_CLOSE_FAIL ticket=%I64u symbol=%s code=%u %s (retrying)",tk,sym,trade.ResultRetcode(),why);}}
   }
   if(InpDeletePending) for(int i=OrdersTotal()-1;i>=0;i--){
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      long mg=OrderGetInteger(ORDER_MAGIC); if(mg==0&&!InpIncludeManual) continue;
      string sym=OrderGetString(ORDER_SYMBOL),why; if(!FlatNow(sym,t,why)) continue;
      if(trade.OrderDelete(tk)){g_deleted++;PrintFormat("CWF_DELETE order=%I64u symbol=%s magic=%I64d %s",tk,sym,mg,why);}
   }
}

void TestOpen(){                                     // tester audit only: open 0.01 at 11:00 NY every weekday and keep it (the helper must close it before breaks / holidays)
   if(!InpTestOpen||!(bool)MQLInfoInteger(MQL_TESTER)) return;
   static int lastKey=0; datetime t=TimeCurrent(); datetime utc=t-SrvOffServer(t); datetime ny=utc-(NyDst(utc)?4:5)*3600; MqlDateTime n; TimeToStruct(ny,n);
   int key=n.year*10000+n.mon*100+n.day; if(key==lastKey||n.hour!=11||n.day_of_week==0||n.day_of_week==6) return;
   if(PositionsTotal()>0) return; lastKey=key; trade.SetExpertMagicNumber(77777); if(trade.Buy(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),_Symbol)) PrintFormat("CWF_TEST_OPEN %s",TimeToString(t));
}

int OnInit(){
   if(InpLeadMinutes<0||InpMinBreakMinutes<1||InpTimerSeconds<1||InpGapBlockMinutes<0) return INIT_PARAMETERS_INCORRECT;
   trade.SetDeviationInPoints(1000); trade.SetAsyncMode(false);
   BuildClock(); MqlDateTime d; TimeToStruct(TimeCurrent(),d); BuildHolidays(d.year);
   EventSetTimer(InpTimerSeconds);
   PrintFormat("CWF_GAP gap_block_minutes=%d",InpGapBlockMinutes);
   PrintFormat("CWF_SPEC enabled=%d lead=%d min_break=%d holidays=%d windows=%d file=%s manual=%d pending=%d srv_utc_offset_h=%.1f",InpEnabled,InpLeadMinutes,InpMinBreakMinutes,InpHolidayRules,ArraySize(g_hol),InpHolidayFile,InpIncludeManual,InpDeletePending,SrvOffServer(TimeCurrent())/3600.0);
   Sweep(); return INIT_SUCCEEDED;
}
void OnDeinit(const int r){EventKillTimer();PrintFormat("CWF_SUMMARY closed=%I64d deleted=%I64d failed_attempts=%I64d",g_closed,g_deleted,g_failed);}
void OnTimer(){Sweep();}
void OnTick(){TestOpen();Sweep();}
