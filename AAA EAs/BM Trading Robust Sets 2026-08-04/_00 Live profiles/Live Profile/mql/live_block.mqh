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
