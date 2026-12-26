#property strict
#define CALYX_COMMENT_LABEL "Nasdaq Morning Momentum"   // CalyxComment 2026-12-20
#include "CalyxComment.mqh"
#include "CalyxFTMOGuard.mqh"
#define OnInit FTMO_StrategyInit
#define OnTick FTMO_StrategyTick
#include "src_b1_morning-momentum.mqh"
#undef OnInit
#undef OnTick
int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }
void OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }
