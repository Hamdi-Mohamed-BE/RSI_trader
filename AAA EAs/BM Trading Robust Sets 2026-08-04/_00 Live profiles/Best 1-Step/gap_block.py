"""2026-12-30 owner: "finish the gap block and test it and once approved update the profiles". FTMO forbidden practice "gap trading" (both phases): no NEW trades
<= 2 h before a market closes for >= 2 h (FTMO Phase Rules 2026-12-21/RULES.md). The Calyx Weekend Flat helper v1.10 (InpGapBlockMinutes=120) marks every Market Watch
symbol with the terminal global CGB_<symbol> (= mark expiry, server time, refreshed every sweep) from 2 h before such a close until the market reopens.
Guard input FTMOGapBlock (default false = old behaviour): while the mark is live
  - every new entry on that symbol is refused, INCLUDING the Gold Breakout "no checks" stop orders (they are opening trades too);
  - own kept stop orders on that symbol are no longer admitted (FTMOStopStillAdmitted -> false, the EA / guard deletes them), also on the no-checks chart.
Closes, SL / TP moves and order removals are never blocked. Positions opened before the window stay (the helper still flattens 30 min before the close)."""

INPUT_ANCHOR = "input bool   FTMOAcceptWithdrawals="
INPUT_LINE = ("input bool   FTMOGapBlock=false;   // 2026-12-30 owner: FTMO 'gap trading' - true = no new entries / stop orders on a symbol while the Calyx Weekend Flat helper marks it "
              "(CGB_<symbol>, from 2 h before a >= 2 h close); false = old behaviour\n")
FUNC = ("bool FTMOGapBlocked(const string symbol){   // 2026-12-30 (gap_block.py)\n"
        "   if(!FTMOGapBlock)return false;\n"
        "   string k=\"CGB_\"+symbol;\n"
        "   return GlobalVariableCheck(k) && GlobalVariableGet(k)>(double)TimeCurrent();\n"
        "}\n")
FUNC_ANCHOR = "bool FTMOFreeStop(const MqlTradeRequest &q)"
NEWS = "   if(entry && !FTMOFreeStop(r) && InpCalyxNewsBlock && CNO_NewsBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,\"news window on \"+r.symbol);}\n"
GAP = "   if(entry && FTMOGapBlocked(r.symbol)){FTMOUnlock(lock);return FTMOReject(result,\"gap-trading window on \"+r.symbol+\" (<= 2 h before a market close of >= 2 h)\");}   // 2026-12-30 gap_block.py\n"
STILL = "bool FTMOStopStillAdmitted(const ulong ticket) {\n"
STILL_GAP = STILL + "   if(FTMOGapBlock && OrderSelect(ticket) && FTMOGapBlocked(OrderGetString(ORDER_SYMBOL)))return false;   // 2026-12-30 gap_block.py: before the no-checks shortcut\n"


def guard(g):
    if 'FTMOGapBlocked' in g: return g
    for a in (INPUT_ANCHOR, FUNC_ANCHOR, NEWS, STILL): assert g.count(a) == 1, ('gap_block anchor', a[:60], g.count(a))
    i = g.index(INPUT_ANCHOR); g = g[:i] + INPUT_LINE + g[i:]
    i = g.index(FUNC_ANCHOR); g = g[:i] + FUNC + g[i:]
    return g.replace(NEWS, GAP + NEWS).replace(STILL, STILL_GAP)


# ---------------------------------------------------------------- installers (guarded Best 1-Step installer -> every firm installer built from it)
# -GapBlock ON|OFF ('' = ON). ON needs the weekend-flat helper (it sets the marks): helper input InpGapBlockMinutes=120 + guard input FTMOGapBlock=true on every chart.
I_PARAM = "    [ValidateSet('','ON','OFF')][string]$WeekendFlat='',\n"
I_PARAM_NEW = I_PARAM + "    [ValidateSet('','ON','OFF')][string]$GapBlock='',   # 2026-12-30: FTMO gap-trading block ('' = ON)\n"
I_READ = "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)\n"
I_READ_NEW = I_READ + ("if(-not $GapBlock){$GapBlock='ON'}   # 2026-12-30 gap_block.py: FTMO 'gap trading' (both phases)\n"
                       "if($GapBlock -eq 'ON' -and $WeekendFlat -ne 'ON'){Write-Host 'Gap-trading block needs the weekend / holiday flat helper (weekend flat is OFF): gap block OFF.' -ForegroundColor Yellow;$GapBlock='OFF'}\n"
                       "if($GapBlock -eq 'ON'){Write-Host 'Gap-trading block: ON - no new trades or stop orders from 2 h before any market close of 2 h or more (weekends, holidays). Open trades are kept until the flat time.' -ForegroundColor Cyan}"
                       "else{Write-Host 'Gap-trading block: OFF - EAs may open trades in the last 2 h before a weekend / holiday close (FTMO forbidden practice).' -ForegroundColor Yellow}\n")
I_INP = ";$inputs['InpCalyxNewsBlock']=if($NewsGuard -ne 'OFF'){'true'}else{'false'}"
I_INP_NEW = I_INP + ";$inputs['FTMOGapBlock']=if($GapBlock -eq 'ON'){'true'}else{'false'}"
I_CHART = "Add-CalyxWeekendFlatChart $WeekendFlat $profile $dataRoot ([string]$portfolio[0].BrokerSymbol) ''"
I_CHART_NEW = I_CHART + " $(if($GapBlock -eq 'ON'){120}else{0})"


def installer(s):
    crlf = '\r\n' in s; s = s.replace('\r\n', '\n')
    if '$GapBlock' not in s:
        for a in (I_PARAM, I_READ, I_INP, I_CHART): assert s.count(a) == 1, ('gap_block installer anchor', a[:60], s.count(a))
        s = s.replace(I_PARAM, I_PARAM_NEW).replace(I_READ, I_READ_NEW).replace(I_INP, I_INP_NEW).replace(I_CHART, I_CHART_NEW)
    return s.replace('\n', '\r\n') if crlf else s


# shared helper-chart function (Calyx-InstallChoices.ps1): optional -GapBlockMinutes, default 0 = old chart text (every other installer unchanged)
S_SIG = "function Add-CalyxWeekendFlatChart([string]$Mode, [string]$ChartDir, [string]$DataRoot, [string]$Symbol, [string]$ExpertRoot) {"
S_SIG_NEW = "function Add-CalyxWeekendFlatChart([string]$Mode, [string]$ChartDir, [string]$DataRoot, [string]$Symbol, [string]$ExpertRoot, [int]$GapBlockMinutes = 0) {   # 2026-12-30: > 0 = gap-trading marks (helper v1.10)"
S_TEST = "InpTestOpen=false\n</inputs>"
S_TEST_NEW = "InpTestOpen=false$(if($GapBlockMinutes -gt 0){\"`r`nInpGapBlockMinutes=$GapBlockMinutes\"})\n</inputs>"


def shared(s):
    crlf = '\r\n' in s; s = s.replace('\r\n', '\n')
    if 'GapBlockMinutes' not in s:
        for a in (S_SIG, S_TEST): assert s.count(a) == 1, ('gap_block shared anchor', a[:60], s.count(a))
        s = s.replace(S_SIG, S_SIG_NEW).replace(S_TEST, S_TEST_NEW)
    return s.replace('\n', '\r\n') if crlf else s
