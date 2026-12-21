#property strict
#define CALYX_COMMENT_LABEL "Gold 3-Way Breakout"   // CalyxComment 2026-12-20
#include "CalyxComment.mqh"
#include "../../RiskSupport.mqh"
#include "CalyxNoOpposite.mqh"   // Best 1-Step 2026-11-17: no-opposite rule
#define OnInit UR_StrategyInit
#define OnTick UR_StrategyTick
#define OnTimer UR_StrategyTimer
#include "src_352f595c0b2f.mqh"
#undef OnInit
#undef OnTick
#undef OnTimer
int OnInit(){if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}
void OnTick(){if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);CNO_Tick();UR_StrategyTick();}
