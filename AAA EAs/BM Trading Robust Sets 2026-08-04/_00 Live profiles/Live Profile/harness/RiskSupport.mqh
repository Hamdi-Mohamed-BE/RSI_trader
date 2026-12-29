#ifndef CALYX_CURRENT14_ORB05_RISK_MQH
#define CALYX_CURRENT14_ORB05_RISK_MQH
// Allocation only. There is no FTMO phase, $50 cap or shared daily-loss governor.
input int InpPortfolioRiskMode=0; // 0=current equity percentage; 1=fixed USD
input double InpPortfolioPercent=0.5;
input double InpPortfolioFixedUSD=50.0;
input long InpPortfolioExpectedLogin=0;
input string InpPortfolioExpectedServer="";
input string InpPortfolioExpectedSymbol="";
input string InpPortfolioInstallNonce="";
datetime ur_last_heartbeat=0;
bool ur_binding_warning=false;

// ---- Calyx Live profile risk (2026-12-29, owner: "build the live profile bat for exness make it ask for risk max and min").
// InpLiveRisk=false (default): every function below is unused and sizing is the old fixed % of the current balance (tested EX5 behaviour).
// InpLiveRisk=true: risk % = InpLiveRiskMax at the closed-balance peak, falling linearly to InpLiveRiskMin at InpLiveDDSpan % below the peak
// (InpLiveRiskMin beyond that) = study scheme DDL (Live Profile 10K 2026-12-29). Budget = balance x risk %, capped at InpLiveMaxRiskMoney.
// Peak = highest closed balance since InpLiveStart from the deal history; deposits / withdrawals move the peak by the same amount.
input bool   InpLiveRisk=false;          // Calyx Live: dynamic risk + account caps (installer sets true); false = old fixed % sizing
input double InpLiveRiskMax=3.0;         // Calyx Live: risk % of balance at the closed-balance peak
input double InpLiveRiskMin=1.0;         // Calyx Live: risk % of balance at InpLiveDDSpan % below the peak (and lower)
input double InpLiveDDSpan=15.0;         // Calyx Live: drawdown % from the peak where risk reaches the minimum
input double InpLiveOpenRiskCap=9.0;     // Calyx Live: max total open risk of all positions to their stop loss, % of balance (0 = off)
input double InpLiveDailyStop=6.0;       // Calyx Live: no new entries after today's closed loss reaches this % of the day-start balance (0 = off)
input double InpLiveMaxRiskMoney=2500.0; // Calyx Live: max risk per trade in account currency (0 = off)
input double InpLiveMinCut=0.5;          // Calyx Live: an entry cut to fit the open-risk cap must still risk at least this % of balance
input double InpLiveMinLotMultiple=1.5;  // Calyx Live: broker minimum lot only when it risks <= this x the budget, else skip
input long   InpLiveStart=0;             // Calyx Live: peak tracking start (server time, unix); installer sets the install time
datetime lr_cache_time=0; double lr_cache_pct=0.0, lr_cache_peak=0.0;

bool LR_IsTradeDeal(const long type){ return type==DEAL_TYPE_BUY || type==DEAL_TYPE_SELL; }

double LR_DealAmount(const ulong d)
{ return HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_COMMISSION)+HistoryDealGetDouble(d,DEAL_FEE); }

// Highest closed balance since InpLiveStart (balance operations shift the peak, they are not gains or losses).
double LR_Peak()
{
 double bal=AccountInfoDouble(ACCOUNT_BALANCE);
 if(!HistorySelect((datetime)MathMax(InpLiveStart,0),TimeCurrent()+86400))return bal;
 int n=HistoryDealsTotal(); double total=0.0;
 for(int i=0;i<n;i++){ulong d=HistoryDealGetTicket(i); if(d>0) total+=LR_DealAmount(d);}
 double run=bal-total, peak=run;
 for(int i=0;i<n;i++)
 {
  ulong d=HistoryDealGetTicket(i); if(d==0)continue;
  double a=LR_DealAmount(d); run+=a;
  if(LR_IsTradeDeal(HistoryDealGetInteger(d,DEAL_TYPE))) peak=MathMax(peak,run); else peak+=a;
 }
 return MathMax(peak,bal);
}

double LR_Percent()
{
 if(TimeCurrent()==lr_cache_time && lr_cache_pct>0)return lr_cache_pct;
 double bal=AccountInfoDouble(ACCOUNT_BALANCE), peak=LR_Peak();
 double dd=peak>0?MathMax(0.0,(peak-bal)/peak*100.0):0.0, span=MathMax(InpLiveDDSpan,0.0001);
 double pct=InpLiveRiskMax-(InpLiveRiskMax-InpLiveRiskMin)*MathMin(dd/span,1.0);
 lr_cache_time=TimeCurrent(); lr_cache_pct=pct; lr_cache_peak=peak; return pct;
}

double LR_Budget()
{
 double bal=AccountInfoDouble(ACCOUNT_BALANCE), b=bal*LR_Percent()/100.0;
 if(InpLiveMaxRiskMoney>0) b=MathMin(b,InpLiveMaxRiskMoney);
 return b;
}

bool LR_InputsValid()
{
 if(!InpLiveRisk)return true;
 bool ok=MathIsValidNumber(InpLiveRiskMax)&&MathIsValidNumber(InpLiveRiskMin)&&InpLiveRiskMin>0&&InpLiveRiskMax>=InpLiveRiskMin&&InpLiveRiskMax<=10
  &&InpLiveDDSpan>0&&InpLiveOpenRiskCap>=0&&InpLiveDailyStop>=0&&InpLiveMaxRiskMoney>=0&&InpLiveMinCut>=0&&InpLiveMinLotMultiple>=1&&InpPortfolioRiskMode==0;
 if(!ok)Print("Calyx Live: invalid live-risk inputs (min must be > 0 and <= max <= 10, percentage mode only).");
 return ok;
}
// ---- end Calyx Live profile risk


bool UR_BindingOK()
{
 bool ok=(InpPortfolioExpectedLogin==0||AccountInfoInteger(ACCOUNT_LOGIN)==InpPortfolioExpectedLogin)
  &&(InpPortfolioExpectedServer==""||AccountInfoString(ACCOUNT_SERVER)==InpPortfolioExpectedServer)
  &&(InpPortfolioExpectedSymbol==""||_Symbol==InpPortfolioExpectedSymbol)
  &&AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
 if(!ok&&!ur_binding_warning){Print("CURRENT14+ORB05: account/server/symbol binding changed or account is not hedging; trading stopped. Re-run setup for the new account.");ur_binding_warning=true;}
 return ok;
}

double UR_USDConversion()
{
 string currency=AccountInfoString(ACCOUNT_CURRENCY);
 if(currency=="USD")return 1.0;
 // Non-standard cent currencies require an explicit broker conversion, not a guessed factor.
 if(StringLen(currency)!=3||currency=="USC"||currency=="EUC"||currency=="GBC")return 0.0;
 for(int i=0;i<SymbolsTotal(false);i++)
 {
  string name=SymbolName(i,false);
  string base=SymbolInfoString(name,SYMBOL_CURRENCY_BASE);
  string profit=SymbolInfoString(name,SYMBOL_CURRENCY_PROFIT);
  if(!((base=="USD"&&profit==currency)||(base==currency&&profit=="USD")))continue;
  if(!SymbolSelect(name,true))continue;
  MqlTick tick={};
  if(!SymbolInfoTick(name,tick)||tick.bid<=0||tick.ask<=0||tick.ask<tick.bid)continue;
  // Never size a fresh trade using an old conversion quote.
  if(TimeCurrent()-tick.time>300)continue;
  return base=="USD"?tick.bid:1.0/tick.ask;
 }
 Print("CURRENT14+ORB05: no fresh direct USD/account-currency conversion; new entry skipped. Percentage mode is available.");
 return 0.0;
}

double UR_RiskBudget()
{
 if(!UR_BindingOK())return 0.0;
 double equity=AccountInfoDouble(ACCOUNT_BALANCE);   // Best 1-Step no guard 2026-12-08: current balance (was equity)
 double budget=InpLiveRisk?LR_Budget():(InpPortfolioRiskMode==1?InpPortfolioFixedUSD*UR_USDConversion():equity*InpPortfolioPercent/100.0);   // Calyx Live 2026-12-29
 if(!MathIsValidNumber(budget)||budget<=0||equity<=0)return 0.0;
 if(InpLiveRisk)PrintFormat("CALYX_LIVE_RISK pct=%.4f peak=%.2f balance=%.2f budget=%.2f",lr_cache_pct,lr_cache_peak,equity,budget);
 PrintFormat("UNIVERSAL_RISK mode=%d budget=%.8f equity=%.8f percent=%.8f currency=%s; broker minimum/rounding and costs can exceed target",InpPortfolioRiskMode,budget,equity,InpPortfolioPercent,AccountInfoString(ACCOUNT_CURRENCY));
 return budget;
}

double UR_RiskMultiplier()
{
 // All native strategy risk inputs are calibrated to 0.5% by the package.
 // This conversion makes every requested trade budget dynamic, including fixed USD.
 double equity=AccountInfoDouble(ACCOUNT_BALANCE);   // Best 1-Step no guard 2026-12-08: current balance (was equity)
 return equity>0?UR_RiskBudget()/(equity*0.005):0.0;
}

bool UR_InputsValid(const double calibration)
{
 return MathAbs(calibration-0.5)<1e-10&&InpPortfolioRiskMode>=0&&InpPortfolioRiskMode<=1
  &&MathIsValidNumber(InpPortfolioPercent)&&InpPortfolioPercent>0&&InpPortfolioPercent<=10
  &&MathIsValidNumber(InpPortfolioFixedUSD)&&InpPortfolioFixedUSD>0&&LR_InputsValid()&&UR_BindingOK();
}

void UR_Heartbeat(const long magic,const bool force=false)
{
 if(MQLInfoInteger(MQL_TESTER)||InpPortfolioInstallNonce==""||!UR_BindingOK())return;
 datetime now=TimeGMT();if(!force&&now-ur_last_heartbeat<10)return;
 int f=FileOpen("CalyxCurrent14ORB05-"+IntegerToString(magic)+".tsv",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
 if(f==INVALID_HANDLE){Print("CURRENT14+ORB05: unable to write initialization status.");return;}
 FileWriteString(f,IntegerToString((long)now)+"\t"+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"\t"+AccountInfoString(ACCOUNT_SERVER)+"\t"+_Symbol+"\t"+IntegerToString(magic)+"\t"+InpPortfolioInstallNonce+"\t"+IntegerToString(InpPortfolioRiskMode)+"\t"+DoubleToString(InpPortfolioFixedUSD,8)+"\n");
 FileClose(f);ur_last_heartbeat=now;
}
#endif
