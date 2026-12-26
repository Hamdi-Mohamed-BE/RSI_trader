#property strict
#define CALYX_COMMENT_LABEL "Nasdaq ORB Selective"   // CalyxComment 2026-12-20
#include "CalyxComment.mqh"
#include "CalyxFTMOGuard.mqh"
#define OnInit FTMO_StrategyInit
#define OnTick FTMO_StrategyTick
#define OnTimer FTMO_StrategyTimer
#include "src_orb05_bcb3f981fbf1.mqh"
#undef OnInit
#undef OnTick
#undef OnTimer
int OnInit(){if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED;return FTMO_StrategyInit();}
void OnTick(){if(FTMOPulse())FTMO_StrategyTick();}
void OnTimer(){if(FTMOPulse())FTMO_StrategyTimer();}
