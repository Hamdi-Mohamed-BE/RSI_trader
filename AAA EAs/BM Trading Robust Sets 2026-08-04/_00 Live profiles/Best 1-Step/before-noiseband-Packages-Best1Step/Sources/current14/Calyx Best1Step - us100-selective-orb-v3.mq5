#property strict
#define CALYX_COMMENT_LABEL "Nasdaq ORB Selective"   // CalyxComment 2026-12-20
#include "CalyxComment.mqh"
#include "../../RiskSupport.mqh"
#include "CalyxNoOpposite.mqh"   // Best 1-Step 2026-11-17: no-opposite rule
#define OnInit UR_StrategyInit
#define OnTick UR_StrategyTick
#define OnTimer UR_StrategyTimer
#include "src_483e2ea9567c.mqh"
#undef OnInit
#undef OnTick
#undef OnTimer
int OnInit(){if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}
void OnTick(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);CNO_Tick();UR_StrategyTick();}
void OnTimer(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTimer();}
