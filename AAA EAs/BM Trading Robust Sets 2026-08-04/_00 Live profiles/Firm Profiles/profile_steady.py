"""Steady 12 (owner 2026-12-25: "add this profile here, do not replace current, add new folder, you give it a name"). Study: Best Profile Search 2026-12-25 (search.py pick P3_PICK):
current Best 1-Step 12 minus Nasdaq 5M, plus NQ Box B2 and Gold Breakout QL on BTCUSD (same EA, same inputs as on gold, own magic) = 13 charts / 12 strategies, every chart 0.5%.
  11 Best 1-Step EAs  -> Best 1-Step guarded code / the EXACT Best 1-Step no-guard EX5 + SET files (copied)
  nq-box-b2           -> profile_a.nqb_text / nqb_inputs (as Profile A / Aggressive)
  btc-gold-breakout   -> guarded: the Best 1-Step Gold Breakout graph (gbql_stop transform), BTCUSD M30, magic 26122531, real stop orders, no guard checks (as on gold);
                         no guard: the Best 1-Step no-guard Gold Breakout EX5 (copied) with its SET on BTCUSD and magic 26122531.
Guard change in THIS profile only: FTMOOcoPairMagic2 (default 26122531) - the BTC buy + sell stop pair also counts once, as the simulation assumed.
Guarded: key STF, folder "_00 Live profiles/Firm Steady 12/1-Step". No guard: Packages/Steady12."""
import importlib.util, json, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


AG = load('profile_agg_for_steady', HERE / 'profile_agg.py'); PA = AG.PA; B1 = AG.B1
read, write, sub1, sha = B1.read, B1.write, B1.sub1, B1.sha
FROM_B1 = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'us100-selective-orb-v3', 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb', 'gold-breakout-ql',
           'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout', 'donchian-scalper', 'range-breakout-gold']   # 2026-12-29 (later) owner: "update steady to be like this: Steady 12 OLD + Nasdaq 5M" (NightFollow B out again; RSI VWAP + Selective back; Nasdaq 5M added)
OLD_NG = LIVE / 'Firm Profiles/before-nightfollow-Packages-Steady12'   # RSI VWAP + Selective V3 are no longer in Packages/Best1Step: their exact tested files come from the previous Steady 12 package (FIRM-STEADY12-20261226)   # 2026-12-29 owner: XAU RSI VWAP + US100 Selective ORB V3 removed, Gold NightFollow B added   # 2026-12-26 owner: Range Breakout Gold replaces EMA3
ROSTER = FROM_B1 + ['nq-box-b2', 'btc-gold-breakout']
TAG = 'STF'; VERSION = 'FIRM-STEADY12-20261229-NAS14'; SCRIPT = 'Install-Steady12-Firms.ps1'; NG = LIVE / 'Packages/Steady12'
BTC_SRC = HERE / 'EA/Gold Breakout QL BTC.mq5'   # = Best 1-Step Gold Breakout source + InpWeekdaysOnly (default false = unchanged)
BTC_MAGIC = '26122531'; BTC_ALIASES = ['BTCUSD', 'BTCUSDT', 'BTCUSD.', 'BTC/USD', 'BITCOIN', 'BTCUSDm']


def btc_inputs():
    v = B1.gb_inputs(False); assert v['InpMagic'] == '26120301'; v['InpMagic'] = BTC_MAGIC
    v.update(InpWeekdaysOnly='true')   # owner 2026-12-25 weekend question: FTMO BTCUSD has Saturday breaks of 2-16 h -> no BTC trading Sat / Sun (both phases)
    v.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=BTC_MAGIC, FTMOStopOrdersNoChecks='true'); return v   # as the gold chart: always placed (guard checks skipped)


def guard2(g):
    PRC = load('priority_close', HERE / 'priority_close.py'); g = PRC.guard(g)   # 2026-12-30 owner: P5 priority close inputs (default OFF)
    PND = load('pending_rule', HERE / 'pending_rule.py'); g = PND.guard(g)   # 2026-12-30 owner: pending orders not counted + resized (default OFF)
    a = "input long   FTMOOcoPairMagic=26120301;"
    g = sub1(g, a, a + "\ninput long   FTMOOcoPairMagic2=" + BTC_MAGIC + ";   // Steady 12 2026-12-25: BTC Gold Breakout pair also counts once; 0 = off")
    g = sub1(g, "      if(FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) {",
             "      if((FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) || (FTMOOcoPairMagic2>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic2)) {")
    return g


def configure():
    PA.ROSTER = list(ROSTER); PA.TAG = TAG; PA.VERSION = VERSION; PA.SCRIPT = SCRIPT
    PA.EXTRA = {'nq-box-b2': PA.EXTRA['nq-box-b2'] if 'nq-box-b2' in PA.EXTRA else AG.EXTRA['nq-box-b2'],
                'btc-gold-breakout': dict(label='BTC Gold Breakout', symbol='BTCUSD', timeframe='M30', period=30, source=B1.GB_SRC, preshim=True)}
    PA.TEXT = {'nq-box-b2': AG.NQB_TEXT, 'btc-gold-breakout': lambda noguard: ''}
    PA.INPUTS = {'nq-box-b2': AG.NQB_INPUTS, 'btc-gold-breakout': btc_inputs}
    PA.ALIASES = {'BTCUSD': BTC_ALIASES}; PA.GUARD_INPUTS = set()
    B1.CC.LABELS.update({'nq-box-b2': 'Nasdaq Premarket Box', 'btc-gold-breakout': 'BTC Channel Breakout'})


def build_guarded(folder='Firm Steady 12'):
    configure(); PA.setup_b1(LIVE / folder); B1.WORD = 'fourteen'
    inc = B1.P4.flat_include

    def flat_include(slug, target, shim, noguard):
        if slug == 'btc-gold-breakout':
            assert shim and not noguard; return B1.C9.graph_copy(BTC_SRC, target, {}, True, B1.GS.gbql)   # the Gold Breakout guarded graph + InpWeekdaysOnly
        return inc(slug, target, shim, noguard)
    B1.P4.flat_include = flat_include
    g = B1.guard_text; B1.guard_text = lambda: guard2(g())
    anyb = json.loads(read(B1.ANY / 'PACKAGE.json')); edge = json.loads(read(B1.EDGE / 'Package.json'))
    B1.build_guarded(anyb, edge); B1.write_installers()
    p = LIVE / folder / '1-Step' / SCRIPT; s = p.read_bytes().decode('utf-8')
    a = "UK100=@('UK100'"; assert s.count(a) == 1; s = s.replace(a, "BTCUSD=@(" + ','.join("'" + x + "'" for x in BTC_ALIASES) + ");" + a); p.write_bytes(s.encode('utf-8'))
    pk = json.loads(read(LIVE / folder / '1-Step/PACKAGE.json')); assert [e['slug'] for e in pk['entries']] == ROSTER, [e['slug'] for e in pk['entries']]
    gb = {e['slug']: e for e in pk['entries']}
    g_ = read(LIVE / folder / '1-Step/CalyxFTMOGuard.mqh'); assert 'FTMOOcoPairMagic2=' + BTC_MAGIC in g_
    print('Built guarded Steady 12,', len(ROSTER), 'charts; BTC / gold GB EX5', gb['btc-gold-breakout']['expert_sha'][:12], gb['gold-breakout-ql']['expert_sha'][:12], flush=True)


def build_noguard():
    B1.NOGUARD = NG; B1.SLUGS = list(ROSTER); b1ng = LIVE / 'Packages/Best1Step'; b1 = json.loads(read(b1ng / 'Package.json'))
    if NG.exists(): shutil.rmtree(NG)
    (NG / 'Experts').mkdir(parents=True); (NG / 'Sets').mkdir(); entries = []
    B1.cno_check(); B1.ng_risksupport()
    for e in b1['entries']:   # exact Best 1-Step no-guard files (natively parity-tested there)
        if e['key'] not in FROM_B1: continue
        shutil.copy2(b1ng / e['expert'], NG / e['expert']); shutil.copy2(b1ng / e['settings'], NG / e['settings'])
        entries.append(dict(e, copied_from='Packages/Best1Step', copied_sha256=sha(b1ng / e['expert'])))
    old = json.loads(read(OLD_NG / 'Package.json'))
    for e in old['entries']:
        if e['key'] in FROM_B1 and e['key'] not in {x['key'] for x in entries}:
            shutil.copy2(OLD_NG / e['expert'], NG / e['expert']); shutil.copy2(OLD_NG / e['settings'], NG / e['settings'])
            entries.append(dict(e, copied_from='previous Packages/Steady12 (' + old['version'] + ')', copied_sha256=sha(OLD_NG / e['expert'])))
    assert sorted(e['key'] for e in entries) == sorted(FROM_B1), [e['key'] for e in entries]
    # NQ Box B2: research wrapper exactly as the Aggressive no-guard build (profile_agg.build_noguard research())
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')
    folder = NG / 'Sources' / 'nqb2'; folder.mkdir(parents=True)
    for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
    write(folder / 'src_std_nq-box-b2.mqh', B1.cno_text(AG.NQB_TEXT(True))); name = 'Calyx Steady12 - nq-box-b2'
    write(folder / (name + '.mq5'), B1.cno_wrapper(flat.format(inc='src_std_nq-box-b2.mqh')))
    closure = B1.C9.expansion(folder, name + '.mq5'); assert '<Trade/Trade.mqh>' not in closure and 'CNO_Tick();UR_StrategyTick();' in closure
    B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NG / 'Experts' / (name + '.ex5'))
    v = dict(AG.NQB_INPUTS(), InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
             InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    B1.BL.write(NG / 'Sets/nq-box-b2.set', '\n'.join(k + '=' + str(x) for k, x in v.items()) + '\n')
    entries.append(dict(key='nq-box-b2', label='NQ Box B2', canonical='USTEC', period=1, magic=int(v['InpMagic']), hourly=False, expert='Experts/' + name + '.ex5', settings='Sets/nq-box-b2.set',
                        inputs=v, di_input=None, research_source=str(PA.NQB_SRC), research_sha256=sha(PA.NQB_SRC)))
    # BTC chart: the Best 1-Step no-guard Gold Breakout text (gb_text(True)) on the BTC source (+ InpWeekdaysOnly), own wrapper / magic
    gb = next(e for e in entries if e['key'] == 'gold-breakout-ql'); old = B1.GB_SRC; B1.GB_SRC = BTC_SRC
    try: btext = B1.gb_text(True)
    finally: B1.GB_SRC = old
    folder = NG / 'Sources' / 'btcgb'; folder.mkdir(parents=True)
    for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
    write(folder / 'src_std_btc-gold-breakout.mqh', B1.cno_text(btext)); bname = 'Calyx Steady12 - btc-gold-breakout'
    write(folder / (bname + '.mq5'), B1.cno_wrapper(flat.format(inc='src_std_btc-gold-breakout.mqh')))
    B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (bname + '.mq5')); shutil.copy2(folder / (bname + '.ex5'), NG / 'Experts' / (bname + '.ex5'))
    st = read(NG / gb['settings']); assert st.count('InpMagic=26120301\n') == 1
    st = st.replace('InpMagic=26120301\n', 'InpMagic=' + BTC_MAGIC + '\nInpWeekdaysOnly=true\n'); write(NG / 'Sets/btc-gold-breakout.set', st)
    entries.append(dict(gb, key='btc-gold-breakout', label='BTC Gold Breakout', canonical='BTCUSD', magic=int(BTC_MAGIC), expert='Experts/' + bname + '.ex5', settings='Sets/btc-gold-breakout.set',
                        inputs=dict(gb['inputs'], InpMagic=BTC_MAGIC, InpWeekdaysOnly='true'), research_source=str(BTC_SRC), research_sha256=sha(BTC_SRC)))
    entries.sort(key=lambda e: ROSTER.index(e['key']))
    assert [e['key'] for e in entries] == ROSTER and len({e['magic'] for e in entries}) == len(ROSTER)
    for name_ in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(b1ng / name_, NG / name_)
    B1.ng_risksupport()
    text = B1.BL.read(b1ng / 'Install-Portfolio.ps1')
    for old, new, count in [('.Count -ne 11', '.Count -ne 14', 3), ('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - STEADY 12 PORTFOLIO (NO GUARD)', None),
                            ("UK100 = @('UK100'", "BTCUSD = @(" + ', '.join("'" + x + "'" for x in BTC_ALIASES) + "); UK100 = @('UK100'", 1),
                            ("@('USDJPY', 'USTEC', 'XAUUSD', 'UK100')", "@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'BTCUSD')", 1),
                            ('CalyxBest1StepSetup', 'CalyxSteady12Setup', None)]:
        found = text.count(old); assert found and (count is None or found == count), (old, found); text = text.replace(old, new)
    B1.BL.write(NG / 'Install-Portfolio.ps1', text)
    B1.BL.save(NG / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx STEADY12 NOGUARD', entries=entries, orb_keys=[e for e in ['us100-selective-orb-v3'] if e in ROSTER],
                                         default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False, shared_daily_stop=False, adaptive_governor=False,
                                         selection='Best Profile Search 2026-12-25 P3_PICK (greedy search on 2020-23 starts, in-sample): Best 1-Step - Nasdaq 5M + NQ Box B2 + BTC Gold Breakout. Owner 2026-12-29: + Nasdaq 5M back (Profiles Swap NightFollow 2026-12-29 nas.py STD_OLD_NAS).',
                                         compatibility='MT5 demo/live hedging accounts with BTCUSD; percentage of the current balance.', no_live_installation=True, sources=dict(best1step=b1['version'])))
    paths = [NG / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5')] + sorted((NG / 'Experts').glob('*.ex5')) + sorted((NG / 'Sets').glob('*.set'))
    B1.BL.save(NG / 'Checksums.json', {str(p.relative_to(NG)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard Steady 12,', len(entries), 'charts', flush=True)
