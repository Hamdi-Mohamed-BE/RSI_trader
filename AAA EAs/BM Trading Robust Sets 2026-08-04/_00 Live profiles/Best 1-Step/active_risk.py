"""2026-12-24 owner: "i want the risk limit per symbol won't matter as long as the total active trades (only active trades) is +- 2.5%".
Live cause: Nasdaq Efficiency Breakout (USTEC) and XAU RSI VWAP (XAUUSD) were refused on 2026-12-24 by "aggregate/symbol risk cap": the guard counted the two
Gold Channel Breakout pending stop orders (buy + sell, only one can ever fill) as open risk (~1% of 2.02% counted, 1.05% really open).
Guard: new input FTMOCountPendingRisk (default false): pending orders are no longer counted in the total cap, the symbol cap or the daily-loss reserve; only
open positions (exact loss at their stop, never below their original stop risk, as before). Installer: per-symbol cap always OFF (FTMOSymbolRiskMultiple 0).
Consequence (disclosed): a Gold Channel Breakout stop order filling later is not re-checked (FTMOStopOrdersNoChecks), so open risk can reach 2.5% + one gold order (~0.5%)."""


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


def guard(g):
    g = sub1(g, 'input double FTMOOpenRiskPercent=2.5;',
             'input bool   FTMOCountPendingRisk=false;   // 2026-12-24 owner: false = only OPEN positions count in the open-risk / symbol caps and the daily reserve\ninput double FTMOOpenRiskPercent=2.5;')
    g = sub1(g, '   for(int k=0;k<OrdersTotal();k++) {', '   for(int k=0;FTMOCountPendingRisk && k<OrdersTotal();k++) {   // 2026-12-24: pending orders skipped unless FTMOCountPendingRisk')
    return g


def installer(s):
    s = sub1(s, "$SymbolRiskCap=Read-CalyxSymbolRiskCap $SymbolRiskCap ([bool]$ValidateOnly)",
             "$SymbolRiskCap='NONE'   # 2026-12-24 owner: no per-symbol cap; only open trades count toward the 2.5% total\n$SymbolRiskCap=Read-CalyxSymbolRiskCap $SymbolRiskCap ([bool]$ValidateOnly)")
    s = sub1(s, 'Write-Host ("Open-risk caps: total 2.5% of the current balance if every stop loss is hit; per symbol "',
             'Write-Host ("Open-risk caps: total 2.5% of the current balance if every OPEN trade\'s stop loss is hit (pending orders not counted); per symbol "')
    return s
