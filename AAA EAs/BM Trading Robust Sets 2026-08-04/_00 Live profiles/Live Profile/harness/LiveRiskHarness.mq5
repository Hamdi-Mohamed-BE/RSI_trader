// TEST-ONLY tester harness for the Calyx Live account rules (2026-12-29). Same RiskSupport.mqh / CalyxNoOpposite.mqh / CNO_Trade.mqh as Packages/Live13.
// Run on XAUUSD.exm1 M1, $10k, InpLiveRisk=true, MAX 3 / MIN 1, cap 9%, daily stop 1%, max money 200, min cut 0.5%, min-lot x1.5.
#property strict
#define CALYX_COMMENT_LABEL "Live Harness"
#include "CalyxComment.mqh"
#include "RiskSupport.mqh"
#include "CalyxNoOpposite.mqh"
#include "CNO_Trade.mqh"
CTrade g; int step=0; datetime day0=0; ulong pend=0; int fails=0;
void Check(string name,bool ok,string detail){ if(!ok)fails++; PrintFormat("CHECK %s %s | %s",name,ok?"PASS":"FAIL",detail); }
double Per(double dist){ double p=0, x=SymbolInfoDouble(_Symbol,SYMBOL_ASK); if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,x,x-dist,p)) return 0; return -p; }   // loss of 1 lot over dist
double Ask(){ return SymbolInfoDouble(_Symbol,SYMBOL_ASK); }
bool Direct(double vol,double sl,ulong magic=999){ MqlTradeRequest r={}; MqlTradeResult s={}; r.action=TRADE_ACTION_DEAL; r.symbol=_Symbol; r.volume=vol; r.type=ORDER_TYPE_BUY;
 r.price=Ask(); r.sl=sl; r.magic=magic; r.deviation=50; r.type_filling=ORDER_FILLING_IOC; long f=SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE); if((f&SYMBOL_FILLING_FOK)!=0) r.type_filling=ORDER_FILLING_FOK; return ::OrderSend(r,s); }
void CloseAll(){ CTrade c; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>0) c.PositionClose(t,50);} }
double LastVol(){ ulong best=0; double v=0; datetime bt=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t>best){best=t; v=PositionGetDouble(POSITION_VOLUME);} } return v; }
int OnInit(){ g.SetExpertMagicNumber(4242); g.SetDeviationInPoints(50); return INIT_SUCCEEDED; }
void OnTick()
{
 CNO_Tick();
 datetime now=TimeCurrent(); if(day0==0) day0=now-(now%86400);
 int d=(int)((now-day0)/86400); double a=Ask(), bal=AccountInfoDouble(ACCOUNT_BALANCE);
 if(step==0 && d==0 && now-day0>3600*2)
 {
  double pct=LR_Percent(), bud=LR_Budget();
  Check("A_pct_at_peak",MathAbs(pct-3.0)<1e-9,StringFormat("pct %.4f peak %.2f bal %.2f",pct,lr_cache_peak,bal));
  Check("A_money_cap",MathAbs(bud-200.0)<1e-6,StringFormat("budget %.2f (3%% = %.2f, cap 200)",bud,bal*0.03));
  double per=Per(50); bool ok=g.Buy(1.0,_Symbol,0,a-50,0,"B");
  double v=LastVol(); double exp=MathFloor(200.0/per/0.01+1e-9)*0.01;
  Check("B_round_down_to_budget",ok && MathAbs(v-exp)<1e-9,StringFormat("asked 1.00 lots, got %.2f, expected %.2f (risk %.2f)",v,exp,v*per));
  Direct(0.12,a-50); double or1=LR_OpenRisk();
  ok=g.Buy(1.0,_Symbol,0,a-50,0,"D"); v=LastVol(); double room=900.0-or1; exp=MathFloor(room/per/0.01+1e-9)*0.01;
  Check("D_cut_to_fit_cap",ok && MathAbs(v-exp)<1e-9 && v*per<=room+1e-6,StringFormat("open risk %.2f room %.2f -> %.2f lots (risk %.2f)",or1,room,v,v*per));
  double or2=LR_OpenRisk(); ok=g.Buy(1.0,_Symbol,0,a-50,0,"E");
  Check("E_cap_full_refused",!ok,StringFormat("open risk %.2f of 900, retcode %u %s",or2,g.ResultRetcode(),g.ResultComment()));
  CloseAll();
  ok=g.Buy(0.01,_Symbol,0,a-250,0,"F1"); v=LastVol();
  Check("F1_min_lot_within_1.5x",ok && MathAbs(v-0.01)<1e-9,StringFormat("0.01 lot risks %.2f vs 1.5 x 200",0.01*Per(250)));
  ok=g.Buy(0.01,_Symbol,0,a-350,0,"F2");
  Check("F2_min_lot_above_1.5x_refused",!ok,StringFormat("0.01 lot risks %.2f > 300: %s",0.01*Per(350),g.ResultComment()));
  CloseAll();
  double p1=LR_Peak(), b1=AccountInfoDouble(ACCOUNT_BALANCE); lr_cache_time=0; double pc1=LR_Percent();
  TesterWithdrawal(500.0); lr_cache_time=0; double p2=LR_Peak(), b2=AccountInfoDouble(ACCOUNT_BALANCE), pc2=LR_Percent();
  double ex2=3.0-2.0*MathMin(((p2-b2)/p2*100.0)/15.0,1.0);
  Check("W_withdrawal_moves_peak",MathAbs((p1-p2)-500.0)<0.01 && MathAbs(pc2-ex2)<1e-9 && MathAbs((p1-b1)-(p2-b2))<0.01,StringFormat("peak %.2f -> %.2f, balance %.2f -> %.2f, pct %.4f -> %.4f",p1,p2,b1,b2,pc1,pc2));
  step=1;
 }
 if(step==1 && d==1 && now-day0-86400>3600*2)
 {
  bool ok=g.BuyStop(0.01,a+200,_Symbol,a+150,0,ORDER_TIME_GTC,0,"P"); pend=g.ResultOrder();
  Check("G_pending_placed",ok,StringFormat("buy stop #%I64u",pend));
  Direct(1.0,0,777); step=2;
 }
 if(step==2)
 {
  for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(t==0)continue; double pr=PositionGetDouble(POSITION_PROFIT);
   if(pr<=-130){ CTrade c; c.PositionClose(t,50); step=3; break; }
   if(pr>=400){ CTrade c; c.PositionClose(t,50); Direct(1.0,0,777); break; } }
 }
 if(step==3)
 {
  lr_cache_time=0; double bal3=AccountInfoDouble(ACCOUNT_BALANCE); bool stopped=LR_DailyStopped();
  double pk=LR_Peak(), pct=LR_Percent(), dd=(pk-bal3)/pk*100.0, exp=3.0-2.0*MathMin(dd/15.0,1.0);
  Check("H_ddl_formula",MathAbs(pct-exp)<1e-9 && pct<3.0,StringFormat("peak %.2f balance %.2f dd %.3f%% pct %.4f expected %.4f",pk,bal3,dd,pct,exp));
  Check("G_daily_stop_active",stopped,"closed loss today >= 1% of the day-start balance");
  bool ok=g.Buy(0.01,_Symbol,0,a-20,0,"G"); Check("G_entry_refused",!ok,g.ResultComment());
  step=4; 
 }
 if(step==4 && now-day0-86400>3600*2+0)   // LR_Tick deletes the own pending order within 10 s
 {
  static datetime t4=0; if(t4==0) t4=now;
  if(now-t4>=30){ bool exists=OrderSelect(pend); Check("G_own_pending_deleted",!exists,StringFormat("order #%I64u",pend)); step=5; }
 }
 if(step==5 && d>=2 && now-day0-2*86400>3600*2)
 {
  bool ok=g.Buy(0.01,_Symbol,0,a-20,0,"N"); Check("N_next_day_allowed",ok,StringFormat("%u %s",g.ResultRetcode(),g.ResultComment()));
  CloseAll(); PrintFormat("HARNESS DONE fails=%d",fails); step=6;
 }
}
