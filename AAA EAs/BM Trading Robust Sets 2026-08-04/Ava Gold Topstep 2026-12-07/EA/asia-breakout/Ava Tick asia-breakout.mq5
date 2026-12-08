#property copyright "Native MT5 port prepared from the AAA Final strategy configuration"
#property version   "1.00"
#property strict
#define AAA_STRATEGY_ID 2
#define AAA_STRATEGY_NAME "AAA Final Asia Breakout"
#define AAA_DEFAULT_ENABLED true
#define AAA_DEFAULT_RISK 1.0
#define AAA_DEFAULT_RR 3.0
#define AAA_DEFAULT_MAGIC 290729
#define AAA_DEFAULT_MARKOV_FILTER true
input bool InpAdaptivePortfolioControls=false;
// ===== RESEARCH COPY 2026-12-07 (Ava Nasdaq Topstep): round every order price to the symbol tick size. NEVER attach to a live chart. =====
double CalyxTickRound(const string sym,const double p)
  {
   double ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE); int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   if(p<=0.0 || ts<=0.0) return p;
   return NormalizeDouble(MathRound(p/ts)*ts,dg);
  }
bool CalyxTickOrderSend(const MqlTradeRequest &q,MqlTradeResult &res)
  {
   MqlTradeRequest r=q; string s=(r.symbol=="" ? _Symbol : r.symbol);
   if((r.action==TRADE_ACTION_DEAL || r.action==TRADE_ACTION_PENDING) && r.position==0)   // owner 2026-12-07: "just use 1 micro contract or 1 contract"
      r.volume=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN);
   r.price=CalyxTickRound(s,r.price); r.sl=CalyxTickRound(s,r.sl); r.tp=CalyxTickRound(s,r.tp); r.stoplimit=CalyxTickRound(s,r.stoplimit);
   if(r.action==TRADE_ACTION_SLTP && r.position>0 && PositionSelectByTicket(r.position)
      && MathAbs(PositionGetDouble(POSITION_SL)-r.sl)<1e-9 && MathAbs(PositionGetDouble(POSITION_TP)-r.tp)<1e-9)
     { ZeroMemory(res); res.retcode=TRADE_RETCODE_DONE; return true; }   // the rounded stop equals the current one: nothing to change
   return OrderSend(r,res);
  }
#define OrderSend CalyxTickOrderSend
#include "AAA_Final_Strategy_Engine.mqh"
