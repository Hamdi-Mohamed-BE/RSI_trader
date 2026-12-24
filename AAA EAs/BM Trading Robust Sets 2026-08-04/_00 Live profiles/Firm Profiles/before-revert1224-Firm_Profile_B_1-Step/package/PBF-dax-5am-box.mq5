#property strict
#define CALYX_COMMENT_LABEL "DAX 5am Box"   // CalyxComment 2026-12-20
#include "CalyxComment.mqh"
#include "CalyxFTMOGuard.mqh"
#define OnInit FTMO_StrategyInit
#define OnTick FTMO_StrategyTick
#include "src_pa_dax-5am-box.mqh"
#undef OnInit
#undef OnTick
int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }
void OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }
