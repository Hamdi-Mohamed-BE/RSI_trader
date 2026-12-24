// Reels Batch 2026-12-23: buy at InpBuyHour:InpBuyMinute (UTC), close at InpSellHour:InpSellMinute (UTC), no stop / target, fixed notional, every day the market trades.
#property strict
#include <Trade/Trade.mqh>
input int    InpBuyHour=21;
input int    InpBuyMinute=0;
input int    InpSellHour=23;
input int    InpSellMinute=0;
input int    InpServerUtcOffsetHours=0;   // Exness tester server clock = UTC
input double InpNotionalUSD=10000.0;
input bool   InpWeekdaysOnly=false;
input int    InpMagic=26122301;
CTrade g_t; int g_last_day=-1;
bool Has(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) return true; } return false; }
void CloseAll(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong k=PositionGetTicket(i); if(k && PositionGetInteger(POSITION_MAGIC)==InpMagic && PositionGetString(POSITION_SYMBOL)==_Symbol) g_t.PositionClose(k); } }
int OnInit(){ g_t.SetExpertMagicNumber(InpMagic); g_t.SetTypeFillingBySymbol(_Symbol); return INIT_SUCCEEDED; }
void OnTick()
  {
   datetime u=TimeCurrent()-InpServerUtcOffsetHours*3600; MqlDateTime m; TimeToStruct(u,m);
   int now=m.hour*60+m.min, buy=InpBuyHour*60+InpBuyMinute, sell=InpSellHour*60+InpSellMinute;
   bool inside = buy<sell ? (now>=buy && now<sell) : (now>=buy || now<sell);
   if(Has()){ if(!inside) CloseAll(); return; }
   int dk=(int)(u/86400); if(sell<buy && now<sell) dk--;
   if(!inside || dk==g_last_day || (now>buy+5 && buy<sell)) return;
   if(InpWeekdaysOnly && (m.day_of_week==0 || m.day_of_week==6)) return;
   MqlTick t; if(!SymbolInfoTick(_Symbol,t) || t.ask<=0) return;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), mn=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double cs=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE);
   double lots=MathMax(mn,MathFloor(InpNotionalUSD/(t.ask*cs)/step)*step);
   if(g_t.Buy(lots,_Symbol,0,0,0,"hour hold")) g_last_day=dk;
  }
