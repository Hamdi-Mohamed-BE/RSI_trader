"""Research copy of the production Nasdaq 5M source (PLAN.md): inputs -> globals set from a compiled case table (InpCase), weekend flat, OnTester export.
build(cases, folder) writes N5Opt.mq5 + the three includes into folder and returns the source text."""
import hashlib, re, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
SRC_DIR = B / 'Nasdaq 5M Carry Replace Deployment 2026-11-09/EA'; SRC = SRC_DIR / 'Nasdaq 5M DI Wide ATR EA.mq5'
PROD_SET = B / 'Nasdaq 5M Final 2026-11-24/Nasdaq 5M - standalone production (DI ON, 1pct).set'
SRC_SHA = '80aca5f5103f'
FIELDS = ['tf', 'hh', 'mm', 'ema', 'di', 'short', 'slope', 'minbody', 'maxdist', 'mindist', 'rvp', 'rvmin', 'stopmode', 'stopatr', 'stoppct',
          'trail', 'trailatr', 'trailstart', 'target', 'rr', 'close', 'wf']
# B0 = production as the profile installs it (DI ON) + weekend flat
B0 = dict(tf=5, hh=9, mm=30, ema=12, di=14, short=1, slope=0, minbody=0.0, maxdist=0.0, mindist=0.0, rvp=0, rvmin=0.0, stopmode=0, stopatr=6.0, stoppct=0.6,
          trail=1, trailatr=6.0, trailstart=1.0, target=0, rr=2.5, close=0, wf=1)
APPLY = '''   InpSignalTimeframe=(CV(tf)>=15.0 ? PERIOD_M15 : PERIOD_M5); InpSignalHourNY=(int)CV(hh); InpSignalMinuteNY=(int)CV(mm); InpEMAPeriod=(int)CV(ema);
   InpRequireDIAgreement=CV(di)>0.0; InpDIPeriod=(CV(di)>0.0 ? (int)CV(di) : 14); InpAllowShort=CV(short)>0.0; InpRequireEMASlope=CV(slope)>0.0;
   InpMinimumBodyATR=CV(minbody); InpMaximumEMADistanceATR=CV(maxdist); InpMinimumEMADistanceATR=CV(mindist); InpRelativeVolumePeriod=(int)CV(rvp);
   InpMinimumRelativeVolume=CV(rvmin); InpStopMode=(ENUM_N5_STOP_MODE)(int)CV(stopmode); InpInitialStopATR=CV(stopatr); InpInitialStopPercent=CV(stoppct);
   InpUseATRTrailing=CV(trail)>0.0; InpTrailingATR=CV(trailatr); InpTrailStartR=CV(trailstart); InpUseFixedTarget=CV(target)>0.0; InpRewardRisk=CV(rr);
   InpCloseAtSessionEnd=CV(close)>0.0; g_wf=CV(wf)>0.0;'''


def prod_values():
    out = {}
    for line in PROD_SET.read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.startswith(';'): k, v = line.split('=', 1); out[k.strip()] = v.split('||')[0].strip()
    return out


def build(cases, folder: Path):
    src = SRC.read_text(encoding='utf-8'); assert hashlib.sha256(SRC.read_bytes()).hexdigest().startswith(SRC_SHA)
    assert cases and all(set(c) == set(FIELDS) for c in cases)
    lines = src.split('\n'); names = []; out = []
    for i, l in enumerate(lines):
        if 19 <= i <= 83 and re.match(r'\s*input\s+group', l): continue
        m = re.match(r'(\s*)input\s+(\w+)\s+(\w+)\s*=', l) if 19 <= i <= 83 else None
        if m: names.append(m.group(3)); l = l.replace('input ', '', 1)
        out.append(l)
    src = '\n'.join(out); assert len(names) == 51, len(names)
    pv = prod_values(); base = []; missing = []
    for n in names:
        m = re.search(rf'\n\s*(\w+)\s+{n}\s*=\s*([^;]+);', src); typ = m.group(1)
        if n not in pv: missing.append(n); continue          # not in the production SET -> the source default applies, as in production
        v = pv[n]
        if typ == 'bool': v = 'true' if v.lower() in ('true', '1') else 'false'
        elif typ == 'ENUM_TIMEFRAMES': v = f'(ENUM_TIMEFRAMES){v}'
        elif typ == 'ENUM_N5_STOP_MODE': v = f'(ENUM_N5_STOP_MODE){v}'
        elif typ == 'ENUM_MA_METHOD': v = f'(ENUM_MA_METHOD){v}'
        elif typ == 'string': v = '"' + v + '"'
        base.append(f'   {n}={v};')
    assert set(missing) <= {'InpTrailMAPeriod', 'InpTrailMAMethod', 'InpTrailMAStartR', 'InpCarryMode', 'InpLateCutoffMinuteNY', 'InpAdaptivePortfolioControls', 'InpUseMATrailing', 'InpInitialStopPercent'}, missing
    src = src.replace('#include "..\\..\\_Shared\\CalyxAdaptivePortfolio.mqh"', '#include "CalyxAdaptivePortfolio.mqh"')
    for a, b in [('Print("N5EMA order rejected: "', 'g_fail_entry++; Print("N5EMA order rejected: "'),
                 ('Print("N5EMA stop modification failed: "', 'g_fail_modify++; Print("N5EMA stop modification failed: "')]:
        assert src.count(a) == 1, a; src = src.replace(a, b)
    for a in ('Print("N5EMA time close failed: "', 'Print("N5EMA session close failed: "', '{ Print("N5EMA carry close failed: "'):
        assert src.count(a) == 1, a; src = src.replace(a, a.replace('Print(', 'g_fail_close++; Print(', 1))
    rows = ',\n'.join('{' + ','.join(repr(float(c[f])) for f in FIELDS) + '}' for c in cases)
    head = (f'input int InpCase=-1;   // research: -1 = production SET, weekend flat OFF (parity); >= 0 = row of CASES\ninput string InpTag="n5opt";\n'
            f'bool g_wf=false; int g_fail_entry=0,g_fail_modify=0,g_fail_close=0;\n'
            + ''.join(f'#define F_{f} {i}\n' for i, f in enumerate(FIELDS)) +
            f'#define NF {len(FIELDS)}\nconst double CASES[{len(cases)}][NF]={{\n{rows}}};\n')
    a = 'CTrade g_trade;'; assert src.count(a) == 1; src = src.replace(a, head + a)
    setup = ('void ApplyCase()\n  {\n' + '\n'.join(base) + '\n   g_wf=false;\n   if(InpCase<0) return;\n'
             f'   if(InpCase>={len(cases)}) {{ InpEnableTrading=false; return; }}\n' + re.sub(r'CV\((\w+)\)', lambda m: f'CASES[InpCase][F_{m.group(1)}]', APPLY) + '\n  }\n\n'
             'void WeekendFlat()\n  {\n   ulong ticket=0;\n   if(!g_wf || !SelectOurPosition(ticket)) return;\n   MqlDateTime ny; TimeToStruct(ServerToNewYork(TimeCurrent()),ny);\n'
             '   if(!((ny.day_of_week==5 && ny.hour*60+ny.min>=16*60+25) || ny.day_of_week==6 || ny.day_of_week==0)) return;\n'
             '   g_trade.SetExpertMagicNumber((ulong)InpMagic); g_trade.SetDeviationInPoints(InpMaximumDeviationPoints);\n'
             '   if(!g_trade.PositionClose(ticket,(ulong)InpMaximumDeviationPoints)) { g_fail_close++; Print("N5EMA weekend close failed: ",g_trade.ResultRetcodeDescription()); }\n  }\n\n')
    a = 'int OnInit()\n  {\n'; assert src.count(a) == 1; src = src.replace(a, setup + a + '   ApplyCase();\n')
    a = 'void OnTick()\n  {\n'; assert src.count(a) == 1; src = src.replace(a, a + '   WeekendFlat();\n')
    src += '''
string Tag(){return InpTag+"-"+(string)InpCase;}
double OnTester()
  {
   HistorySelect(0,TimeCurrent());
   int out=FileOpen(Tag()+"-deals.csv",FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   if(out==INVALID_HANDLE) return -1e99;
   FileWrite(out,"ticket","position_id","epoch","entry","type","volume","price","profit","commission","swap","fee","reason","initial_sl","initial_tp");
   for(int i=0;i<HistoryDealsTotal();i++)
     {
      ulong deal=HistoryDealGetTicket(i); if(deal==0) continue;
      long entry=HistoryDealGetInteger(deal,DEAL_ENTRY); if(entry!=DEAL_ENTRY_IN && entry!=DEAL_ENTRY_OUT) continue;
      if(HistoryDealGetString(deal,DEAL_SYMBOL)!=_Symbol) continue;
      ulong order=(ulong)HistoryDealGetInteger(deal,DEAL_ORDER);
      FileWrite(out,deal,HistoryDealGetInteger(deal,DEAL_POSITION_ID),(long)HistoryDealGetInteger(deal,DEAL_TIME),entry,HistoryDealGetInteger(deal,DEAL_TYPE),
         HistoryDealGetDouble(deal,DEAL_VOLUME),HistoryDealGetDouble(deal,DEAL_PRICE),HistoryDealGetDouble(deal,DEAL_PROFIT),HistoryDealGetDouble(deal,DEAL_COMMISSION),
         HistoryDealGetDouble(deal,DEAL_SWAP),HistoryDealGetDouble(deal,DEAL_FEE),HistoryDealGetInteger(deal,DEAL_REASON),HistoryOrderGetDouble(order,ORDER_SL),HistoryOrderGetDouble(order,ORDER_TP));
     }
   FileClose(out);
   ulong t=0;
   out=FileOpen(Tag()+"-stats.csv",FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,','); if(out==INVALID_HANDLE) return -1e99;
   FileWrite(out,"net","equity_dd","balance_dd","balance","open_position","trades","fail_entry","fail_modify","fail_close","tick_value","tick_size");
   FileWrite(out,TesterStatistics(STAT_PROFIT),TesterStatistics(STAT_EQUITY_DDREL_PERCENT),TesterStatistics(STAT_BALANCE_DDREL_PERCENT),AccountInfoDouble(ACCOUNT_BALANCE),
      (int)SelectOurPosition(t),TesterStatistics(STAT_TRADES),g_fail_entry,g_fail_modify,g_fail_close,
      SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE),SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE));
   FileClose(out);
   return TesterStatistics(STAT_PROFIT);
  }
'''
    folder.mkdir(parents=True, exist_ok=True)
    for f in ('SafeRegimeFilter.mqh', 'DynamicTrailingSessionFilter.mqh'): shutil.copy2(SRC_DIR / f, folder / f)
    shutil.copy2(B / '_Shared/CalyxAdaptivePortfolio.mqh', folder / 'CalyxAdaptivePortfolio.mqh')
    (folder / 'N5Opt.mq5').write_text(src, encoding='utf-8')
    return src


def include_inputs():
    """Inputs declared in the includes (still real inputs): production SET values."""
    pv = prod_values(); keys = []
    for f in ('SafeRegimeFilter.mqh', 'DynamicTrailingSessionFilter.mqh'):
        keys += re.findall(r'^input\s+\w+\s+(\w+)\s*=', (SRC_DIR / f).read_text(encoding='utf-8'), re.M)
    return {k: pv[k] for k in keys}
