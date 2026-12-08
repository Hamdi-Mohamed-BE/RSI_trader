#property copyright "Calyx Nasdaq momentum research"
#property version   "2.10"
#property strict
// Research copy 2026-09-25 of Nasdaq 5M Candle Momentum DI EA v2.10 (production source unchanged).
// Adds, default OFF: N5_STOP_PERCENT initial stop and slow-MA trailing, to recreate the management seen in the
// user's QUANT_LAB "Momentum v2.0" video (0.60% stop, no target, stop trailed on a slow MA, held overnight).

#include "Funded_Trade.mqh"
#include "src_18ed13e31232.mqh"
#include "src_367712e6111c.mqh"
#include "src_75fa4ea168c0.mqh"

enum ENUM_N5_STOP_MODE
  {
   N5_STOP_ATR=0,
   N5_STOP_SIGNAL_CANDLE=1,
   N5_STOP_PERCENT=2
  };

input group "Signal"
input ENUM_TIMEFRAMES InpSignalTimeframe=PERIOD_M5;
input int    InpSignalHourNY=9;
input int    InpSignalMinuteNY=30;
input int    InpEMAPeriod=12;
input bool   InpAllowLong=true;
input bool   InpAllowShort=true;
input bool   InpRequireEMASlope=false;
input double InpMinimumBodyATR=0.00;
input double InpMaximumBodyATR=0.00;
input double InpMinimumBodyFraction=0.00;
input double InpMinimumEMADistanceATR=0.00;
input double InpMaximumEMADistanceATR=0.00;
input int    InpRelativeVolumePeriod=0;
input double InpMinimumRelativeVolume=0.00;

input group "ADX / DMI direction filter (promoted 2026-09-25 from Nasdaq 5M DI Filter Research 2026-09-23)"
input bool   InpRequireDIAgreement=false; // true: longs need +DI>-DI, shorts need -DI>+DI on the closed signal bar
input int    InpDIPeriod=14;

input group "Stop and target"
input int               InpATRPeriod=14;
input ENUM_N5_STOP_MODE InpStopMode=N5_STOP_ATR;
input double            InpInitialStopATR=4.00;
input double            InpSignalStopBufferATR=0.10;
input double            InpMaximumStopATR=0.00;
input bool              InpUseFixedTarget=false;
input double            InpRewardRisk=2.00;
input bool              InpUseAdaptiveRR=false;
input double            InpAdaptiveStrongBodyATR=1.00;
input double            InpAdaptiveStrongRR=3.00;
input double            InpInitialStopPercent=0.60;   // used only by N5_STOP_PERCENT (percent of entry price)

input group "Position management"
input bool   InpUseATRTrailing=true;
input double InpTrailingATR=6.00;
input double InpTrailStartR=1.00;
input bool   InpUseBreakEven=false;
input double InpBreakEvenTriggerR=1.00;
input double InpBreakEvenLockR=0.00;
input int    InpMaximumHoldingMinutes=0;
input bool   InpCloseAtSessionEnd=true;
input int    InpCloseHourNY=15;
input int    InpCloseMinuteNY=55;
input bool   InpUseMATrailing=false;        // research: stop follows a slow MA (closed bar), never loosened
input int    InpTrailMAPeriod=200;
input ENUM_MA_METHOD InpTrailMAMethod=MODE_EMA;
input double InpTrailMAStartR=0.50;         // start trailing once open profit >= this many R

input group "Time conversion"
input bool InpAutoServerUtcOffsetLive=true;
input int  InpServerUtcOffsetHours=0;

input group "Carry (2026-11-09: REPLACE by default)"
input int    InpCarryMode=2;               // previous trade still open at the signal check: 0 skip the day, 1 late entry after it closes, 2 close it and take today's signal (default), 3 replace only if opposite
input int    InpLateCutoffMinuteNY=930;    // mode 1 only: no late entry after this New York minute (15:30)

input group "Risk and execution"
input bool   InpEnableTrading=true;
input double InpRiskPercent=1.00;
input bool   InpAdaptivePortfolioControls=false;
input double InpMaximumSpreadATR=0.00;
input long   InpMagic=862020;
input int    InpMaximumDeviationPoints=50;

CTrade g_trade;
int g_ema_handle=INVALID_HANDLE;
int g_atr_handle=INVALID_HANDLE;
int g_adx_handle=INVALID_HANDLE;
int g_trail_ma_handle=INVALID_HANDLE;
datetime g_last_bar_time=0;

double NormalizePrice(const double price)
  {
   return NormalizeDouble(price,(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS));
  }

double NormalizeLots(const double raw_lots)
  {
   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(raw_lots<=0.0 || minimum<=0.0 || maximum<=0.0 || step<=0.0) return 0.0;
   double lots=MathCeil((MathMin(raw_lots,maximum)-1e-12)/step)*step;
   lots=MathMax(minimum,MathMin(maximum,lots));
   if(lots>raw_lots+1e-12)
      PrintFormat("Risk sizing rounded %.8f lots up to broker-valid %.8f lots; actual risk exceeds the selected target.",raw_lots,lots);
   return lots;
  }

double LotsForRisk(const ENUM_ORDER_TYPE type,const double entry,const double stop)
  {
   // The research executable is hard-capped at one percent per trade.
   double applied_risk=MathMin(InpRiskPercent,1.00);
   const double adaptive=CalyxAdaptiveRiskMultiplier(InpAdaptivePortfolioControls,InpMagic);
   if(adaptive<=0.0) return 0.0;
   double cash=AccountInfoDouble(ACCOUNT_EQUITY)*applied_risk*adaptive/100.0;
   double one_lot=0.0;
   if(cash<=0.0 || !OrderCalcProfit(type,_Symbol,1.0,entry,stop,one_lot)) return 0.0;
   one_lot=MathAbs(one_lot);
   if(one_lot<=0.0) return 0.0;
   return NormalizeLots(cash/one_lot);
  }

bool ReadIndicatorValue(const int handle,const int shift,double &value)
  {
   double buffer[];
   if(handle==INVALID_HANDLE || CopyBuffer(handle,0,shift,1,buffer)!=1) return false;
   value=buffer[0];
   return value>0.0;
  }

int ServerUtcOffsetSeconds()
  {
   if(!InpAutoServerUtcOffsetLive || (bool)MQLInfoInteger(MQL_TESTER))
      return InpServerUtcOffsetHours*3600;
   datetime server=TimeTradeServer();
   datetime utc=TimeGMT();
   if(server<=0 || utc<=0) return InpServerUtcOffsetHours*3600;
   return (int)MathRound((double)(server-utc)/1800.0)*1800;
  }

datetime BuildUtcTime(const int year,const int month,const int day,const int hour)
  {
   MqlDateTime value;
   ZeroMemory(value);
   value.year=year;
   value.mon=month;
   value.day=day;
   value.hour=hour;
   return StructToTime(value);
  }

int NthSunday(const int year,const int month,const int nth)
  {
   MqlDateTime first;
   TimeToStruct(BuildUtcTime(year,month,1,0),first);
   int first_sunday=1+((7-first.day_of_week)%7);
   return first_sunday+(nth-1)*7;
  }

int NewYorkUtcOffsetHours(const datetime utc_time)
  {
   MqlDateTime parts;
   TimeToStruct(utc_time,parts);
   datetime dst_start=BuildUtcTime(parts.year,3,NthSunday(parts.year,3,2),7);
   datetime dst_end=BuildUtcTime(parts.year,11,NthSunday(parts.year,11,1),6);
   return (utc_time>=dst_start && utc_time<dst_end ? -4 : -5);
  }

datetime ServerToNewYork(const datetime server_time)
  {
   datetime utc_time=server_time-ServerUtcOffsetSeconds();
   return utc_time+NewYorkUtcOffsetHours(utc_time)*3600;
  }

int NewYorkDateKey(const datetime server_time)
  {
   MqlDateTime ny;
   TimeToStruct(ServerToNewYork(server_time),ny);
   return ny.year*10000+ny.mon*100+ny.day;
  }

bool IsNewYorkTime(const datetime server_time,const int hour,const int minute)
  {
   MqlDateTime ny;
   TimeToStruct(ServerToNewYork(server_time),ny);
   return ny.day_of_week>=1 && ny.day_of_week<=5 && ny.hour==hour && ny.min==minute;
  }

bool IsAtOrAfterSessionClose(const datetime server_time)
  {
   MqlDateTime ny;
   TimeToStruct(ServerToNewYork(server_time),ny);
   if(ny.day_of_week<1 || ny.day_of_week>5) return false;
   return ny.hour>InpCloseHourNY || (ny.hour==InpCloseHourNY && ny.min>=InpCloseMinuteNY);
  }

bool IsOurPosition()
  {
   return PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic;
  }

bool SelectOurPosition(ulong &ticket)
  {
   for(int index=PositionsTotal()-1;index>=0;index--)
     {
      ticket=PositionGetTicket(index);
      if(ticket>0 && IsOurPosition()) return true;
     }
   ticket=0;
   return false;
  }

string RiskKey(const ulong identifier)
  {
   return "N5EMA."+(string)InpMagic+"."+(string)identifier+".R";
  }

void StoreInitialRisk()
  {
   ulong ticket=0;
   if(!SelectOurPosition(ticket)) return;
   double open=PositionGetDouble(POSITION_PRICE_OPEN);
   double stop=PositionGetDouble(POSITION_SL);
   ulong identifier=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   double risk=MathAbs(open-stop);
   if(identifier>0 && risk>0.0) GlobalVariableSet(RiskKey(identifier),risk);
  }

double InitialRiskForSelectedPosition()
  {
   ulong identifier=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   string key=RiskKey(identifier);
   if(identifier>0 && GlobalVariableCheck(key))
     {
      double stored=GlobalVariableGet(key);
      if(stored>0.0) return stored;
     }
   return MathAbs(PositionGetDouble(POSITION_PRICE_OPEN)-PositionGetDouble(POSITION_SL));
  }

bool AlreadyTradedOnNewYorkDate(const int date_key)
  {
   datetime now=TimeCurrent();
   if(!HistorySelect(now-4*86400,now+3600)) return false;
   for(int index=HistoryDealsTotal()-1;index>=0;index--)
     {
      ulong deal=HistoryDealGetTicket(index);
      if(deal==0) continue;
      if(HistoryDealGetInteger(deal,DEAL_MAGIC)!=InpMagic) continue;
      if(HistoryDealGetString(deal,DEAL_SYMBOL)!=_Symbol) continue;
      long entry=HistoryDealGetInteger(deal,DEAL_ENTRY);
      if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_INOUT) continue;
      datetime when=(datetime)HistoryDealGetInteger(deal,DEAL_TIME);
      if(NewYorkDateKey(when)==date_key) return true;
     }
   return false;
  }

bool CurrentSpreadPasses(const double atr)
  {
   if(InpMaximumSpreadATR<=0.0) return true;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick) || tick.ask<=0.0 || tick.bid<=0.0) return false;
   return tick.ask-tick.bid<=InpMaximumSpreadATR*atr;
  }

double RelativeVolume(const int signal_shift)
  {
   if(InpRelativeVolumePeriod<2) return 999.0;
   long signal_volume=iVolume(_Symbol,InpSignalTimeframe,signal_shift);
   if(signal_volume<=0) return 0.0;
   double total=0.0;
   int valid=0;
   for(int shift=signal_shift+1;shift<=signal_shift+InpRelativeVolumePeriod;shift++)
     {
      long volume=iVolume(_Symbol,InpSignalTimeframe,shift);
      if(volume<=0) continue;
      total+=(double)volume;
      valid++;
     }
   if(valid<InpRelativeVolumePeriod/2 || total<=0.0) return 0.0;
   return (double)signal_volume/(total/valid);
  }

double SelectedRewardRisk(const MqlRates &signal,const double atr)
  {
   if(!InpUseAdaptiveRR || atr<=0.0) return InpRewardRisk;
   double body=MathAbs(signal.close-signal.open)/atr;
   return (body>=InpAdaptiveStrongBodyATR ? InpAdaptiveStrongRR : InpRewardRisk);
  }

bool SendEntry(const int direction,const double atr,const MqlRates &signal,const double reward_risk)
  {
   if(!DTS_EntrySessionAllowed()) return false;
   if(!HAMA_SafeRegimeAllowsDirection(direction)) return false;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick)) return false;
   double entry=(direction>0 ? tick.ask : tick.bid);
   double stop=(InpStopMode==N5_STOP_SIGNAL_CANDLE
                ? (direction>0 ? signal.low-InpSignalStopBufferATR*atr : signal.high+InpSignalStopBufferATR*atr)
                : entry-direction*InpInitialStopATR*atr);
   if(InpStopMode==N5_STOP_PERCENT)
      stop=entry-direction*entry*InpInitialStopPercent/100.0;
   if(InpMaximumStopATR>0.0 && MathAbs(entry-stop)>InpMaximumStopATR*atr)
      stop=entry-direction*InpMaximumStopATR*atr;
   stop=NormalizePrice(stop);
   double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   double broker_gap=MathMax((double)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),
                             (double)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL))*point;
   if(direction>0 && stop>=entry-broker_gap) stop=NormalizePrice(entry-broker_gap);
   if(direction<0 && stop<=entry+broker_gap) stop=NormalizePrice(entry+broker_gap);
   double risk=MathAbs(entry-stop);
   double target=0.0;
   if(InpUseFixedTarget)
     {
      target=NormalizePrice(entry+direction*reward_risk*risk);
      if(MathAbs(target-entry)<broker_gap) target=NormalizePrice(entry+direction*broker_gap);
     }
   ENUM_ORDER_TYPE type=(direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   double lots=LotsForRisk(type,entry,stop);
   if(lots<=0.0)
     {
      Print("N5EMA skipped: risk-sized volume is below the broker minimum.");
      return false;
     }
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
   string prefix=(InpUseMarkovRegimeFilter ? "Safe " : "");
   string comment=prefix+(direction>0 ? "N5EMA long" : "N5EMA short");
   bool sent=(direction>0 ? g_trade.Buy(lots,_Symbol,0.0,stop,target,comment)
                          : g_trade.Sell(lots,_Symbol,0.0,stop,target,comment));
   if(sent) StoreInitialRisk();
   else Print("N5EMA order rejected: ",g_trade.ResultRetcodeDescription());
   return sent;
  }

double ExtremeSinceOpen(const bool buy,const datetime opened,const MqlTick &tick)
  {
   int shift=iBarShift(_Symbol,InpSignalTimeframe,opened,false);
   if(shift<0) shift=0;
   int count=shift+1;
   double values[];
   ArraySetAsSeries(values,true);
   double extreme=(buy ? tick.bid : tick.ask);
   if(buy)
     {
      if(CopyHigh(_Symbol,InpSignalTimeframe,0,count,values)==count)
         extreme=MathMax(extreme,values[ArrayMaximum(values)]);
     }
   else
     {
      if(CopyLow(_Symbol,InpSignalTimeframe,0,count,values)==count)
         extreme=MathMin(extreme,values[ArrayMinimum(values)]);
     }
   return extreme;
  }

bool ModifyPosition(const ulong ticket,const double stop)
  {
   double target=PositionGetDouble(POSITION_TP);
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
   if(!g_trade.PositionModify(ticket,NormalizePrice(stop),target))
     {
      Print("N5EMA stop modification failed: ",g_trade.ResultRetcodeDescription());
      return false;
     }
   return true;
  }

void ManagePosition()
  {
   ulong ticket=0;
   if(!SelectOurPosition(ticket)) return;
   datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
   if(InpMaximumHoldingMinutes>0 && TimeCurrent()>=opened+InpMaximumHoldingMinutes*60)
     {
      g_trade.SetExpertMagicNumber((ulong)InpMagic);
      g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
      if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints))
         Print("N5EMA time close failed: ",g_trade.ResultRetcodeDescription());
      return;
     }
   if(InpCloseAtSessionEnd && IsAtOrAfterSessionClose(TimeCurrent()))
     {
      g_trade.SetExpertMagicNumber((ulong)InpMagic);
      g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
      if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints))
         Print("N5EMA session close failed: ",g_trade.ResultRetcodeDescription());
      return;
     }

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick)) return;
   bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;
   double open=PositionGetDouble(POSITION_PRICE_OPEN);
   double current=(buy ? tick.bid : tick.ask);
   double stop=PositionGetDouble(POSITION_SL);
   double initial_risk=InitialRiskForSelectedPosition();
   if(initial_risk<=0.0) return;
   double favorable=(buy ? current-open : open-current);
   double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   double broker_gap=MathMax((double)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),
                             (double)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL))*point;

   if(InpUseBreakEven && favorable>=InpBreakEvenTriggerR*initial_risk)
     {
      double candidate=open+(buy ? 1.0 : -1.0)*InpBreakEvenLockR*initial_risk;
      candidate=(buy ? MathMin(candidate,tick.bid-broker_gap) : MathMax(candidate,tick.ask+broker_gap));
      bool improves=(buy ? candidate>stop+point : stop<=0.0 || candidate<stop-point);
      if(improves) ModifyPosition(ticket,candidate);
     }

   if(InpUseMATrailing && g_trail_ma_handle!=INVALID_HANDLE && favorable>=InpTrailMAStartR*initial_risk)
     {
      double ma=0.0;
      if(ReadIndicatorValue(g_trail_ma_handle,1,ma) && ma>0.0)
        {
         double candidate=(buy ? MathMin(ma,tick.bid-broker_gap) : MathMax(ma,tick.ask+broker_gap));
         candidate=NormalizePrice(candidate);
         stop=PositionGetDouble(POSITION_SL);
         bool improves=(buy ? candidate>stop+point : stop<=0.0 || candidate<stop-point);
         if(improves) ModifyPosition(ticket,candidate);
        }
     }

   if(!InpUseATRTrailing) return;
   if(InpTrailStartR>0.0 && favorable<InpTrailStartR*initial_risk) return;
   double atr=0.0;
   if(!ReadIndicatorValue(g_atr_handle,0,atr)) return;
   double extreme=ExtremeSinceOpen(buy,opened,tick);
   double candidate=extreme+(buy ? -1.0 : 1.0)*InpTrailingATR*atr;
   candidate=(buy ? MathMin(candidate,tick.bid-broker_gap) : MathMax(candidate,tick.ask+broker_gap));
   candidate=NormalizePrice(candidate);
   stop=PositionGetDouble(POSITION_SL);
   bool improves=(buy ? candidate>stop+point : stop<=0.0 || candidate<stop-point);
   if(improves) ModifyPosition(ticket,candidate);
  }

bool DIAgrees(const int direction)
  {
   if(!InpRequireDIAgreement) return true;
   double plus_di[],minus_di[];
   // iADX buffers: 0=ADX, 1=+DI, 2=-DI. Shift 1 is the completed 09:30 NY signal bar.
   if(g_adx_handle==INVALID_HANDLE || CopyBuffer(g_adx_handle,1,1,1,plus_di)!=1 || CopyBuffer(g_adx_handle,2,1,1,minus_di)!=1) return false;
   return (direction>0 ? plus_di[0]>minus_di[0] : minus_di[0]>plus_di[0]);
  }

bool SignalQualityPasses(const int direction,const MqlRates &signal,const double ema,const double previous_ema,const double atr)
  {
   if(atr<=0.0) return false;
   double body=MathAbs(signal.close-signal.open);
   double range=signal.high-signal.low;
   double body_atr=body/atr;
   double body_fraction=(range>0.0 ? body/range : 0.0);
   double distance=MathAbs(signal.close-ema)/atr;
   if(InpMinimumBodyATR>0.0 && body_atr<InpMinimumBodyATR) return false;
   if(InpMaximumBodyATR>0.0 && body_atr>InpMaximumBodyATR) return false;
   if(InpMinimumBodyFraction>0.0 && body_fraction<InpMinimumBodyFraction) return false;
   if(InpMinimumEMADistanceATR>0.0 && distance<InpMinimumEMADistanceATR) return false;
   if(InpMaximumEMADistanceATR>0.0 && distance>InpMaximumEMADistanceATR) return false;
   if(InpRequireEMASlope && ((direction>0 && ema<=previous_ema) || (direction<0 && ema>=previous_ema))) return false;
   if(InpRelativeVolumePeriod>=2 && InpMinimumRelativeVolume>0.0 && RelativeVolume(1)<InpMinimumRelativeVolume) return false;
   return true;
  }

int g_pending_dir=0,g_pending_key=0;

bool TryLateEntry(const MqlRates &bar)
  {
   if(g_pending_dir==0) return false;
   MqlDateTime ny; TimeToStruct(ServerToNewYork(bar.time),ny);
   int key=ny.year*10000+ny.mon*100+ny.day,close_minute=ny.hour*60+ny.min+PeriodSeconds(InpSignalTimeframe)/60;
   if(key!=g_pending_key || close_minute>InpLateCutoffMinuteNY || AlreadyTradedOnNewYorkDate(g_pending_key)) { g_pending_dir=0; return false; }
   ulong ticket=0;
   if(SelectOurPosition(ticket) || !InpEnableTrading) return false;
   double ema=0.0,atr=0.0;
   if(!ReadIndicatorValue(g_ema_handle,1,ema) || !ReadIndicatorValue(g_atr_handle,1,atr)) return false;
   if((g_pending_dir>0 && bar.close<=ema) || (g_pending_dir<0 && bar.close>=ema)) return false;   // the signal side must still hold: wait
   int direction=g_pending_dir; g_pending_dir=0;
   SendEntry(direction,atr,bar,SelectedRewardRisk(bar,atr));
   return true;
  }

// 2026-12-08 live fix (Nasdaq 5M Replace Retry Fix 2026-12-08): on a live server a just-closed position can still be listed for a moment, so REPLACE gave up
// and no entry was taken that day (FTMO 2026-12-08). Live only: wait for the close, then retry today's entry. The strategy tester path is unchanged.
input int    InpLiveRetrySeconds=300;      // live only: keep retrying today's 09:35 entry this many seconds if the close / entry did not go through (0 = off)
int g_retry_dir=0,g_retry_key=0,g_retry_count=0;
datetime g_retry_until=0,g_retry_next=0;
MqlRates g_retry_bar;
double g_retry_atr=0.0;

bool N5WaitFlat(const int milliseconds)
  {
   ulong ticket=0;
   if(MQLInfoInteger(MQL_TESTER)) return !SelectOurPosition(ticket);
   uint started=GetTickCount();
   while(SelectOurPosition(ticket))
     {
      if(GetTickCount()-started>(uint)milliseconds) return false;
      Sleep(100);
     }
   return true;
  }

void N5ArmRetry(const int direction,const int date_key,const MqlRates &bar,const double atr)
  {
   if(MQLInfoInteger(MQL_TESTER) || InpLiveRetrySeconds<=0 || direction==0) return;
   g_retry_dir=direction; g_retry_key=date_key; g_retry_bar=bar; g_retry_atr=atr; g_retry_count=0;
   g_retry_until=TimeCurrent()+InpLiveRetrySeconds; g_retry_next=TimeCurrent()+2;
   Print("N5EMA: today's entry is not done yet; retrying every 5 s for up to ",InpLiveRetrySeconds," s");
  }

void N5Retry()
  {
   if(g_retry_dir==0) return;
   datetime now=TimeCurrent();
   if(AlreadyTradedOnNewYorkDate(g_retry_key)) { g_retry_dir=0; return; }
   if(now>g_retry_until || g_retry_count>=30 || !InpEnableTrading) { Print("N5EMA: retry window over, no entry today"); g_retry_dir=0; return; }
   if(now<g_retry_next) return;
   g_retry_next=now+5; g_retry_count++;
   ulong ticket=0;
   if(SelectOurPosition(ticket))
     {
      int held=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
      if(InpCarryMode==0 || (InpCarryMode==3 && held==g_retry_dir)) { g_retry_dir=0; return; }
      if(InpCarryMode==1) return;
      g_trade.SetExpertMagicNumber((ulong)InpMagic);
      g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
      if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints)) { Print("N5EMA retry ",g_retry_count,": close failed: ",g_trade.ResultRetcodeDescription()); return; }
      if(!N5WaitFlat(5000)) return;
     }
   if(SendEntry(g_retry_dir,g_retry_atr,g_retry_bar,SelectedRewardRisk(g_retry_bar,g_retry_atr))) { Print("N5EMA: entry done on retry ",g_retry_count); g_retry_dir=0; }
  }

void ProcessNewBar()
  {
   MqlRates rates[];
   ArraySetAsSeries(rates,true);
   if(CopyRates(_Symbol,InpSignalTimeframe,0,3,rates)!=3) return;
   if(InpCarryMode==1 && TryLateEntry(rates[1])) return;
   if(!IsNewYorkTime(rates[1].time,InpSignalHourNY,InpSignalMinuteNY)) return;
   int date_key=NewYorkDateKey(rates[1].time);
   ulong ticket=0;
   bool held=SelectOurPosition(ticket);
   if((held && InpCarryMode==0) || AlreadyTradedOnNewYorkDate(date_key) || !InpEnableTrading) return;
   int held_direction=(held ? (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1) : 0);

   double ema=0.0,previous_ema=0.0,atr=0.0;
   if(!ReadIndicatorValue(g_ema_handle,1,ema) || !ReadIndicatorValue(g_ema_handle,2,previous_ema) ||
      !ReadIndicatorValue(g_atr_handle,1,atr)) return;
   if(!CurrentSpreadPasses(atr)) return;
   int direction=(rates[1].close>ema ? 1 : (rates[1].close<ema ? -1 : 0));
   if(direction==0 || (direction>0 && !InpAllowLong) || (direction<0 && !InpAllowShort)) return;
   if(!SignalQualityPasses(direction,rates[1],ema,previous_ema,atr)) return;
   if(!DIAgrees(direction)) return;
   if(held)
     {
      if(InpCarryMode==1) { g_pending_dir=direction; g_pending_key=date_key; return; }
      if(InpCarryMode==3 && held_direction==direction) return;
      g_trade.SetExpertMagicNumber((ulong)InpMagic);
      g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);
      bool closed=g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints);
      if(!closed) Print("N5EMA carry close failed: ",g_trade.ResultRetcodeDescription());
      if(!closed || !N5WaitFlat(5000)) { N5ArmRetry(direction,date_key,rates[1],atr); return; }   // 2026-12-08 live fix
     }
   if(!SendEntry(direction,atr,rates[1],SelectedRewardRisk(rates[1],atr))) N5ArmRetry(direction,date_key,rates[1],atr);
  }

int OnInit()
  {
   if(!DTS_InputsValid()) return INIT_PARAMETERS_INCORRECT;
   bool timeframe_valid=(InpSignalTimeframe==PERIOD_M1 || InpSignalTimeframe==PERIOD_M5 ||
                         InpSignalTimeframe==PERIOD_M15 || InpSignalTimeframe==PERIOD_M30);
   if(!timeframe_valid || InpSignalHourNY<0 || InpSignalHourNY>23 || InpSignalMinuteNY<0 || InpSignalMinuteNY>59 ||
      InpEMAPeriod<2 || InpATRPeriod<2 || InpInitialStopATR<=0.0 || InpSignalStopBufferATR<0.0 ||
      InpRewardRisk<=0.0 || InpAdaptiveStrongRR<=0.0 || InpAdaptiveStrongBodyATR<=0.0 ||
      InpTrailingATR<=0.0 || InpTrailStartR<0.0 || InpBreakEvenTriggerR<0.0 || InpBreakEvenLockR<0.0 ||
      InpRiskPercent<=0.0 || InpRiskPercent>10.0 || InpMaximumHoldingMinutes<0 ||
      InpCloseHourNY<0 || InpCloseHourNY>23 || InpCloseMinuteNY<0 || InpCloseMinuteNY>59 ||
      InpMinimumBodyATR<0.0 || InpMaximumBodyATR<0.0 || InpMinimumBodyFraction<0.0 || InpMinimumBodyFraction>1.0 ||
      InpMinimumEMADistanceATR<0.0 || InpMaximumEMADistanceATR<0.0 || InpRelativeVolumePeriod<0 || InpMinimumRelativeVolume<0.0 || InpDIPeriod<2)
      return INIT_PARAMETERS_INCORRECT;
   g_ema_handle=iMA(_Symbol,InpSignalTimeframe,InpEMAPeriod,0,MODE_EMA,PRICE_CLOSE);
   g_atr_handle=iATR(_Symbol,InpSignalTimeframe,InpATRPeriod);
   if(g_ema_handle==INVALID_HANDLE || g_atr_handle==INVALID_HANDLE) return INIT_FAILED;
   if(InpRequireDIAgreement)
     {
      g_adx_handle=iADX(_Symbol,InpSignalTimeframe,InpDIPeriod);
      if(g_adx_handle==INVALID_HANDLE) return INIT_FAILED;
     }
   if(InpUseMATrailing)
     {
      if(InpTrailMAPeriod<2 || InpTrailMAStartR<0.0) return INIT_PARAMETERS_INCORRECT;
      g_trail_ma_handle=iMA(_Symbol,InpSignalTimeframe,InpTrailMAPeriod,0,InpTrailMAMethod,PRICE_CLOSE);
      if(g_trail_ma_handle==INVALID_HANDLE) return INIT_FAILED;
     }
   if(InpStopMode==N5_STOP_PERCENT && (InpInitialStopPercent<=0.0 || InpInitialStopPercent>10.0)) return INIT_PARAMETERS_INCORRECT;
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_last_bar_time=iTime(_Symbol,InpSignalTimeframe,0);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   if(g_ema_handle!=INVALID_HANDLE) IndicatorRelease(g_ema_handle);
   if(g_atr_handle!=INVALID_HANDLE) IndicatorRelease(g_atr_handle);
   if(g_adx_handle!=INVALID_HANDLE) IndicatorRelease(g_adx_handle);
   if(g_trail_ma_handle!=INVALID_HANDLE) IndicatorRelease(g_trail_ma_handle);
  }

void OnTick()
  {
   DTS_ManageDynamicTrailing(InpMagic);
   ManagePosition();
   N5Retry();   // 2026-12-08 live fix
   datetime bar_time=iTime(_Symbol,InpSignalTimeframe,0);
   if(bar_time<=0 || bar_time==g_last_bar_time) return;
   g_last_bar_time=bar_time;
   ProcessNewBar();
  }
