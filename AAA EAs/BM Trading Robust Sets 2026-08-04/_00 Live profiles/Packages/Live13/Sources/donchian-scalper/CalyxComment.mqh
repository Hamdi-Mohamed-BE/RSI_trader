#ifndef CALYX_COMMENT_MQH
#define CALYX_COMMENT_MQH
// CalyxComment 2026-12-20: clear order comments (Best 1-Step/clear_comments.py). Presentation only.
#ifndef CALYX_COMMENT_LABEL
#define CALYX_COMMENT_LABEL ""
#endif
void CalyxApplyComment(MqlTradeRequest &r)
  {
   if(StringLen(CALYX_COMMENT_LABEL)==0) return;
   if(r.action!=TRADE_ACTION_DEAL && r.action!=TRADE_ACTION_PENDING) return;   // entries, pending orders and EA closes; never SL/TP moves or removals
   r.comment=StringSubstr(CALYX_COMMENT_LABEL,0,31);
  }
#endif
