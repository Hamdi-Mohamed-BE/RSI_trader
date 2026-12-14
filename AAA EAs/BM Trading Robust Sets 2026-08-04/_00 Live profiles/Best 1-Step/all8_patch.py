"""2026-12-15 owner: "build the all 8 version and add it to the profile bats" (Best 1-Step Add Candidates 2026-12-14, set N8).
Asserted edits of build.py (backup build.before-all8.py). Roster: current minus US100 Selective ORB V3, + 3WG momentum module (magic 930930100),
XAU Squeeze, US100 Month-End Flow, FOMC gold (new EA), US100 ORB NY M30, UK100 Monday dip, DMC Fresh US100, ORB Volume Profile. Nasdaq DI default ON."""
from pathlib import Path
P = Path(__file__).with_name('build.py'); s = P.read_text(encoding='utf-8')
def r(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old)); s = s.replace(old, new)
r("VERSION = 'BEST1STEP-20261209'", "VERSION = 'BEST1STEP-20261215'")
r("RESEARCH = ['overnight-bias-orb']   #", "RESEARCH = ['overnight-bias-orb', 'uk100-monday-dip']   # 2026-12-15 all 8: UK100 Monday dip back. Was ['overnight-bias-orb']   #")
r("DROPPED = ['xau-squeeze-momentum-standard', 'gold-band-wave']   #", "DROPPED = ['gold-band-wave', 'us100-selective-orb-v3']   # 2026-12-15 all 8: XAU Squeeze back, US100 Selective ORB V3 removed (Best 1-Step Roster Cut 2026-12-14: no change without it). Was ['xau-squeeze-momentum-standard', 'gold-band-wave']   #")
r("SLUGS = [x for x in C9.SLUGS if x not in DROPPED] + RESEARCH + AAA_NEW + GB_NEW + MOM_NEW + GT_NEW + NEB_NEW + RS_NEW\n"
  "assert len(SLUGS) == 13 and len(set(SLUGS)) == 13 and 'asia-breakout' not in SLUGS and 'uk100-monday-dip' not in SLUGS",
  "# 2026-12-15 all 8 (owner: build the all 8 version): FTMO-AnyBroker wrappers (guarded) / Current14 wrappers (no guard) for three US100 EAs, the Edge 10 ORB Volume Profile, a new FOMC gold EA\n"
  "ANY8 = ['us100-month-end-flow', 'us100-orb-new-york-m30', 'dmc-fresh-reaction-us100']\n"
  "EDGE8 = {'orb-volume-profile': ('ORB Volume Profile', 'XAUUSD', 'M5')}\n"
  "FOMC_NEW = ['fomc-gold']\n"
  "SLUGS = [x for x in C9.SLUGS if x not in DROPPED] + RESEARCH + AAA_NEW + GB_NEW + MOM_NEW + GT_NEW + NEB_NEW + RS_NEW + ANY8 + list(EDGE8) + FOMC_NEW\n"
  "assert len(SLUGS) == 19 and len(set(SLUGS)) == 19 and 'asia-breakout' not in SLUGS and 'us100-selective-orb-v3' not in SLUGS")
r("WORD = 'thirteen'", "WORD = 'nineteen'")
# FOMC gold source / inputs
r("def gt_inputs():",
  "FOMC_SRC = ROOT / 'FOMC Gold Presser EA 2026-12-15/EA/FOMC Gold Presser EA.mq5'   # MT5 port of XAU News Rebuild Raw 2026-12-09 S4; native = Python ledger 44/44 days + sides (NATIVE.json)\n"
  "FOMC = dict(label='FOMC Gold Presser', symbol='XAUUSD', timeframe='M1', period=1)\n"
  "SQZ_TESTED = dict(InpUseMarkovRegimeFilter='true', InpTradeComment='Safe SQZ-H1-STD')   # 2026-12-15: the Full EA preset the add-one screen tested (packages had false)\n\n\n"
  "def fomc_text(noguard):\n"
  "    t = read(FOMC_SRC)\n"
  "    if noguard: t = sub1(t, 'double FomcRiskMoney(){ return AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0; }', 'double FomcRiskMoney(){ return UR_RiskBudget(); }   // Best 1-Step no guard: installer budget')\n"
  "    return t\n\n\n"
  "def fomc_inputs():\n"
  "    v = {m[1]: m[2].strip().strip('\"') for m in re.finditer(r'^input\\s+\\w+\\s+(\\w+)\\s*=\\s*([^;]+);', read(FOMC_SRC), re.M)}\n"
  "    assert v['InpMagic'] == '26121501' and v['InpThresholdA'] == '3.0' and v['InpMinStopA'] == '2.0' and v['InpTargetR'] == '2.0' and v['InpDecisionMinute'] == '50' and v['InpExitMinute'] == '120'\n"
  "    v.update(InpRiskPercent='0.5', InpServerUtcOffsetHours='0', InpAdaptivePortfolioControls='false'); return v\n\n\n"
  "def gt_inputs():")
# guarded
r("        if slug in C9.FROM_ANY:\n", "        if slug in C9.FROM_ANY or slug in ANY8:\n")
r("        elif slug in C9.FROM_EDGE:\n            e = next(x for x in edge['entries'] if x['key'] == slug); label, symbol, timeframe = C9.FROM_EDGE[slug]; assert e['canonical'] == symbol\n",
  "        elif slug in C9.FROM_EDGE or slug in EDGE8:\n            e = next(x for x in edge['entries'] if x['key'] == slug); label, symbol, timeframe = {**C9.FROM_EDGE, **EDGE8}[slug]; assert e['canonical'] == symbol\n")
r("        elif slug == 'relative-strength':\n            label, symbol, timeframe = RS['label']",
  "        elif slug == 'fomc-gold':\n"
  "            label, symbol, timeframe = FOMC['label'], FOMC['symbol'], FOMC['timeframe']; t = fomc_text(False)\n"
  "            t = sub1(t, '#include <Trade/Trade.mqh>', '#include \"FTMO_Trade.mqh\"'); t = re.sub(r'\\bOrderSend\\(', 'FTMOOrderSend(', t); include = 'src_b1_fomc-gold.mqh'; write(pkg / include, t)\n"
  "            shutil.copy2(FOMC_SRC.parent / 'FomcDates.mqh', pkg / 'FomcDates.mqh')\n"
  "            code = ('#property strict\\n#include \"CalyxFTMOGuard.mqh\"\\n#define OnInit FTMO_StrategyInit\\n#define OnTick FTMO_StrategyTick\\n#include \"' + include + '\"\\n#undef OnInit\\n#undef OnTick\\n'\n"
  "                    'int OnInit(){ if(FTMOInit()!=INIT_SUCCEEDED)return INIT_FAILED; return FTMO_StrategyInit(); }\\nvoid OnTick(){ if(FTMOPulse())FTMO_StrategyTick(); }\\n')\n"
  "            assert not re.search(r'void\\s+OnTimer\\s*\\(', t)\n"
  "            write(pkg / f'{stem}.mq5', code); values = fomc_inputs(); source = ('FOMC Gold Presser (S4 port, 2026-12-15)', str(FOMC_SRC), 'XAU News Rebuild S4 rules')\n"
  "        elif slug == 'relative-strength':\n            label, symbol, timeframe = RS['label']")
r("assert values['InpMarketEntries'] == 'true'; values.update(InpEnableMomentum='false', InpEnableBreakout='true', InpEnableTurnOfMonth='false')",
  "assert values['InpMarketEntries'] == 'true'; values.update(InpEnableMomentum='true', InpEnableBreakout='true', InpEnableTurnOfMonth='false')   # 2026-12-15 all 8: + momentum module (930930100)")
r("        if slug == 'nasdaq-5m-candle-momentum': values['InpRequireDIAgreement'] = 'false'          # tested DI OFF (pool stream); the installer asks\n",
  "        if slug == 'nasdaq-5m-candle-momentum': values['InpRequireDIAgreement'] = 'true'          # 2026-12-15: DI ON (Best 1-Step Nasdaq DI ON 2026-12-14); the installer asks\n"
  "        if slug == 'xau-squeeze-momentum-standard': values.update(SQZ_TESTED)\n")
r("nasdaq_di_default='OFF'", "nasdaq_di_default='ON'")
r("sell_nasdaq='stop held in the EA, sold at market (these guards refuse pending orders)'",
  "sell_nasdaq='not in the roster', three_way_gold='breakout + momentum modules, market entries (tested Full EA lane used pending entries)', fomc_gold='new EA 2026-12-15 (FOMC Gold Presser EA 2026-12-15/NATIVE.json)'")
# no guard
r("'usdjpy-london-open-momentum': 'current14', 'ema3': 'current14', 'us100-selective-orb-v3': 'current14', 'xau-rsi-vwap': 'current14'}",
  "'usdjpy-london-open-momentum': 'current14', 'ema3': 'current14', 'us100-selective-orb-v3': 'current14', 'xau-rsi-vwap': 'current14',\n"
  "           'xau-squeeze-momentum-standard': 'current14', 'us100-month-end-flow': 'current14', 'us100-orb-new-york-m30': 'current14', 'dmc-fresh-reaction-us100': 'current14',\n"
  "           'orb-volume-profile': 'edge10'}   # 2026-12-15 all 8")
r("    pick = [(CORE9_NG, e) for e in c9['entries'] if e['key'] != 'nasdaq-5m-candle-momentum' and e['key'] not in DROPPED] + [(P4_NG, e) for e in p4['entries'] if e['key'] in ('nasdaq-5m-candle-momentum', 'overnight-bias-orb')]\n",
  "    pick = [(CORE9_NG, e) for e in c9['entries'] if e['key'] != 'nasdaq-5m-candle-momentum' and e['key'] not in DROPPED] + [(P4_NG, e) for e in p4['entries'] if e['key'] in ('nasdaq-5m-candle-momentum', 'overnight-bias-orb')]\n"
  "    cur = json.loads(read(BL.CURRENT / 'Package.json')); e10 = json.loads(read(LIVE / 'Packages/Edge10/Package.json'))   # 2026-12-15 all 8\n"
  "    pick += [(BL.CURRENT, e) for e in cur['entries'] if e['key'] in ANY8] + [(LIVE / 'Packages/Edge10', e) for e in e10['entries'] if e['key'] in EDGE8]\n")
r("        inputs = dict(e['inputs'], InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')\n        BL.write(NOGUARD / e['settings'], read(root / e['settings']).rstrip('\\r\\n') + '\\nInpCalyxNoOpposite=false\\nInpCalyxNewsBlock=false\\n')\n",
  "        inputs = dict(e['inputs'], InpCalyxNoOpposite='false', InpCalyxNewsBlock='false'); extra = '\\nInpCalyxNoOpposite=false\\nInpCalyxNewsBlock=false\\n'; base = read(root / e['settings']).rstrip('\\r\\n')\n"
  "        over = dict(SQZ_TESTED) if slug == 'xau-squeeze-momentum-standard' else dict(InpEnableMomentum='true') if slug == '3-way-gold' else dict(InpRequireDIAgreement='true') if slug == 'nasdaq-5m-candle-momentum' else {}   # 2026-12-15 all 8\n"
  "        for k, v in over.items():\n"
  "            assert re.search(r'(?m)^' + k + '=', base), (slug, k); base = re.sub(r'(?m)^' + k + '=.*$', k + '=' + v, base); inputs[k] = v\n"
  "        BL.write(NOGUARD / e['settings'], base + extra)\n")
r("    # 2026-12-08 Relative Strength: research source with the asserted live edits, RiskSupport budget + CNO shim\n",
  "    # 2026-12-15 FOMC Gold Presser: new EA (S4 port), RiskSupport budget + CNO shim\n"
  "    folder = NOGUARD / 'Sources' / 'fomc'; folder.mkdir(parents=True, exist_ok=True); fname = 'src_b1_fomc-gold.mqh'; write(folder / fname, cno_text(fomc_text(True)))\n"
  "    shutil.copy2(FOMC_SRC.parent / 'FomcDates.mqh', folder / 'FomcDates.mqh')\n"
  "    fexp = compile_wrapper('fomc-gold', 'fomc', flat.format(inc=fname))\n"
  "    fmin = dict(fomc_inputs(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',\n"
  "                InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')\n"
  "    BL.write(NOGUARD / 'Sets' / 'fomc-gold.set', '\\n'.join(k + '=' + v for k, v in fmin.items()) + '\\n')\n"
  "    entries.append(dict(key='fomc-gold', label=FOMC['label'], canonical='XAUUSD', period=1, magic=int(fmin['InpMagic']), hourly=False, expert=fexp, settings='Sets/fomc-gold.set',\n"
  "                        inputs=fmin, di_input=None, research_source=str(FOMC_SRC), research_sha256=BL.sha(FOMC_SRC)))\n"
  "    # 2026-12-08 Relative Strength: research source with the asserted live edits, RiskSupport budget + CNO shim\n")
r("    assert next(e for e in entries if e['key'] == 'nasdaq-5m-candle-momentum')['inputs']['InpRequireDIAgreement'] == 'false'\n",
  "    assert next(e for e in entries if e['key'] == 'nasdaq-5m-candle-momentum')['inputs']['InpRequireDIAgreement'] == 'true'   # 2026-12-15 DI ON\n")
r("3 Way Gold runs its breakout module only.", "3 Way Gold runs its breakout and momentum modules.")
r("orb_keys=['us100-selective-orb-v3']", "orb_keys=['us100-orb-new-york-m30']")
r("Owner 2026-12-08: Relative Strength added (F14).'", "Owner 2026-12-08: Relative Strength added (F14). Owner 2026-12-15: all 8 (Best 1-Step Add Candidates 2026-12-14 N8): Selective ORB removed; 3WG momentum, XAU Squeeze, Month-End Flow, FOMC gold, US100 ORB NY M30, UK100 Monday dip, DMC Fresh US100, ORB Volume Profile added; Nasdaq DI ON.'")
r("P4.GBW_SRC.parent, FTSE_SRC.parent,", "P4.GBW_SRC.parent, FTSE_SRC.parent, FOMC_SRC.parent,")
P.write_text(s, encoding='utf-8'); print('patched')
