"""Aggressive Top EAs (owner 2026-12-24: "merge these [EAs >= ~100R] into a new profile, call it aggressive top EAs" -> "remove gold ATR candle, remove anything with PF < 1.2"
-> "build the aggressive profile"). Study: Aggressive Top EAs 2026-12-24 (12 lanes, INPUTS-AGG). Every EA at 0.5%.
  nasdaq-5m-candle-momentum, usdjpy-london-open-momentum, overnight-bias-orb, gold-breakout-ql, morning-momentum, usdjpy-gotobi, nasdaq-efficiency-breakout -> Best 1-Step
      (guarded: Best 1-Step guarded code; no guard: the EXACT Best 1-Step no-guard EX5 + SET files, copied)
  noise-band-nasdaq      -> Best 1-Step noiseband.py code (as Profiles A / B)
  nq-box-a1              -> profile_b.nqa1_text / nqa1_inputs (as Profile B)
  nq-box-b2              -> profile_a.nqb_text / nqb_inputs (as Profile A)
  usdjpy-breakout-nyc    -> USDJPY Range Merged EA, G7 slot only, full risk (InpEnableG8 false, magic 26122007)                } two charts so each has its own guard stop-order magic;
  usdjpy-breakout-daily  -> USDJPY Range Merged EA, G8 slot only, full risk (InpEnableG7 false, InpMagic 26122009 -> slot 26122010) } the EA never touches another magic's orders
Guarded: key AGF, folder "_00 Live profiles/Firm Aggressive/1-Step". No guard: Packages/Aggressive."""
import importlib.util, json, re, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


PB = load('profile_b_for_agg', HERE / 'profile_b.py'); PA = PB.PA; B1 = PA.B1; MG = PB.MG
read, write, sub1, sha = B1.read, B1.write, B1.sub1, B1.sha
FROM_B1 = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout']
ROSTER = FROM_B1 + ['noise-band-nasdaq', 'nq-box-a1', 'nq-box-b2', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
TAG = 'AGF'; VERSION = 'FIRM-AGGRESSIVE-20261224'; SCRIPT = 'Install-Aggressive-Firms.ps1'; NG = LIVE / 'Packages/Aggressive'
NQB_TEXT, NQB_INPUTS = PA.nqb_text, PA.nqb_inputs


def uj_inputs(slot, guarded):
    v = MG.inputs(); v.update(InpSlotRiskFactor='1.0')
    if slot == 'g7': v.update(InpEnableG7='true', InpEnableG8='false', InpMagic='26122007'); stop = 26122007
    else: v.update(InpEnableG7='false', InpEnableG8='true', InpMagic='26122009'); stop = 26122010
    if guarded: v.update(FTMOAllowStopOrders='true', FTMOStopOrderMagic=str(stop), FTMOStopOrdersNoChecks='false')   # real stops through every guard check
    return v


EXTRA = {'nq-box-a1': PB.EXTRA['nq-box-a1'], 'nq-box-b2': PA.EXTRA['nq-box-b2'],
         'usdjpy-breakout-nyc': dict(label='USDJPY Breakout NYC', symbol='USDJPY', timeframe='M1', period=1, source=MG.SRC, preshim=True),
         'usdjpy-breakout-daily': dict(PB.EXTRA['usdjpy-breakout-daily'])}
TEXT = {'nq-box-a1': PB.nqa1_text, 'nq-box-b2': NQB_TEXT, 'usdjpy-breakout-nyc': PB.ujd_text, 'usdjpy-breakout-daily': PB.ujd_text}
B1.CC.LABELS.update({'nq-box-a1': 'Nasdaq Premarket Box A1', 'nq-box-b2': 'Nasdaq Premarket Box', 'usdjpy-breakout-nyc': '', 'usdjpy-breakout-daily': ''})   # merged EA writes its own slot comment


def configure():
    PA.ROSTER = list(ROSTER); PA.TAG = TAG; PA.VERSION = VERSION; PA.SCRIPT = SCRIPT; PA.EXTRA = EXTRA; PA.TEXT = TEXT
    PA.INPUTS = {'nq-box-a1': PB.nqa1_inputs, 'nq-box-b2': NQB_INPUTS, 'usdjpy-breakout-nyc': lambda: uj_inputs('g7', True), 'usdjpy-breakout-daily': lambda: uj_inputs('g8', True)}
    PA.ALIASES = {}; PA.GUARD_INPUTS = set()


def build_guarded(folder='Firm Aggressive'):
    configure(); PA.setup_b1(LIVE / folder); B1.WORD = 'twelve'
    anyb = json.loads(read(B1.ANY / 'PACKAGE.json')); edge = json.loads(read(B1.EDGE / 'Package.json'))
    B1.build_guarded(anyb, edge); B1.write_installers(); print('Built guarded Aggressive Top EAs,', len(ROSTER), 'EAs', flush=True)


def build_noguard():
    B1.NOGUARD = NG; B1.SLUGS = list(ROSTER); b1ng = LIVE / 'Packages/Best1Step'; b1 = json.loads(read(b1ng / 'Package.json'))
    if NG.exists(): shutil.rmtree(NG)
    (NG / 'Experts').mkdir(parents=True); (NG / 'Sets').mkdir(); entries = []
    B1.cno_check(); B1.ng_risksupport()
    for e in b1['entries']:   # exact Best 1-Step no-guard files (natively parity-tested there)
        if e['key'] not in FROM_B1: continue
        shutil.copy2(b1ng / e['expert'], NG / e['expert']); shutil.copy2(b1ng / e['settings'], NG / e['settings'])
        entries.append(dict(e, copied_from='Packages/Best1Step', copied_sha256=sha(b1ng / e['expert'])))
    assert sorted(e['key'] for e in entries) == sorted(FROM_B1), [e['key'] for e in entries]
    flat = ('#property strict\n#include "../RiskSupport.mqh"\n#define OnInit UR_StrategyInit\n#define OnTick UR_StrategyTick\n#include "{inc}"\n#undef OnInit\n#undef OnTick\n'
            'int OnInit(){{if(!UR_InputsValid(InpRiskPercent))return INIT_PARAMETERS_INCORRECT;int r=UR_StrategyInit();if(r==INIT_SUCCEEDED)UR_Heartbeat(InpMagic,true);return r;}}\n'
            'void OnTick(){{if(!UR_BindingOK())return;UR_Heartbeat(InpMagic);UR_StrategyTick();}}\n')

    def compile_wrapper(slug, family, text):
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True)
        for n in ('CalyxNoOpposite.mqh', 'CNO_Trade.mqh'): shutil.copy2(B1.CNO / n, folder / n)
        name = 'Calyx Aggressive - ' + slug; write(folder / (name + '.mq5'), B1.cno_wrapper(text))
        closure = B1.C9.expansion(folder, name + '.mq5')
        assert '<Trade/Trade.mqh>' not in closure and '#include "CNO_Trade.mqh"' in closure and 'CNO_Tick();UR_StrategyTick();' in closure, slug
        assert not re.search(B1.DIRECT_SEND, closure), slug
        B1.AF.sources(folder); B1.CC.hook(B1.BL.compile_ea)(folder / (name + '.mq5')); shutil.copy2(folder / (name + '.ex5'), NG / 'Experts' / (name + '.ex5')); return 'Experts/' + name + '.ex5'

    ng_common = dict(InpPortfolioRiskMode='0', InpPortfolioPercent='0.5', InpPortfolioFixedUSD='50.0', InpPortfolioExpectedLogin='0', InpPortfolioExpectedServer='',
                     InpPortfolioExpectedSymbol='', InpPortfolioInstallNonce='', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')

    def research(slug, family, text, inputs, label, canonical, period, src, **more):
        folder = NG / 'Sources' / family; folder.mkdir(parents=True, exist_ok=True); fname = f'src_agg_{slug}.mqh'; write(folder / fname, B1.cno_text(text))
        exp = compile_wrapper(slug, family, flat.format(inc=fname)); v = dict(inputs, **ng_common)
        B1.BL.write(NG / 'Sets' / f'{slug}.set', '\n'.join(k + '=' + str(x) for k, x in v.items()) + '\n')
        entries.append(dict(key=slug, label=label, canonical=canonical, period=period, magic=int(v['InpMagic']), hourly=False, expert=exp, settings=f'Sets/{slug}.set', inputs=v, di_input=None,
                            research_source=str(src), research_sha256=sha(src), **more))

    research(B1.NB.SLUG, 'noiseband', B1.NB.text(True), B1.NB.inputs(), B1.NB.INFO['label'], 'USTEC', 60, B1.NB.SRC)
    research('nq-box-a1', 'nqa1', PB.nqa1_text(True), PB.nqa1_inputs(), 'NQ Box A1', 'USTEC', 1, PA.NQB_SRC)
    research('nq-box-b2', 'nqb2', NQB_TEXT(True), NQB_INPUTS(), 'NQ Box B2', 'USTEC', 1, PA.NQB_SRC)
    g7 = uj_inputs('g7', False); research('usdjpy-breakout-nyc', 'ujn', PB.ujd_text(True), g7, 'USDJPY Breakout NYC', 'USDJPY', 1, MG.SRC)
    g8 = uj_inputs('g8', False); research('usdjpy-breakout-daily', 'ujd', PB.ujd_text(True), g8, 'USDJPY Breakout Daily', 'USDJPY', 1, MG.SRC, second_magic=int(g8['InpMagic']) + 1)
    entries.sort(key=lambda e: ROSTER.index(e['key']))
    assert [e['key'] for e in entries] == ROSTER and len({e['magic'] for e in entries}) == len(ROSTER)
    nas = next(e for e in entries if e['key'] == 'nasdaq-5m-candle-momentum'); st = read(NG / nas['settings'])
    assert 'InpTrailMAPeriod=120' in st and 'InpRequireDIAgreement=true' in st, 'Nasdaq 5M must be the EMA120 DI ON build'
    for name in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(b1ng / name, NG / name)
    B1.ng_risksupport()
    text = B1.BL.read(b1ng / 'Install-Portfolio.ps1')
    for old, new, count in [('CALYX - BEST 1-STEP PORTFOLIO (NO GUARD)', 'CALYX - AGGRESSIVE TOP EAS PORTFOLIO (NO GUARD)', None), ('CalyxBest1StepSetup', 'CalyxAggressiveSetup', None)]:
        found = text.count(old); assert found and (count is None or found == count), (old, found); text = text.replace(old, new)
    assert text.count('.Count -ne 12') == 3 and len(ROSTER) == 12
    B1.BL.write(NG / 'Install-Portfolio.ps1', text)
    B1.BL.save(NG / 'Package.json', dict(version=f'{VERSION}-NOGUARD', profile='Calyx AGGRESSIVE NOGUARD', entries=entries, orb_keys=[], default_percent=0.5, required_margin_mode=2, news=False, ftmo_guard=False,
                                         shared_daily_stop=False, adaptive_governor=False, selection='Aggressive Top EAs 2026-12-24: every EA with ~100R+ 2020-26 and PF >= 1.2, near-copies dropped (hindsight, in-sample).',
                                         compatibility='MT5 demo/live hedging accounts; percentage of the current balance.', no_live_installation=True, sources=dict(best1step=b1['version'])))
    paths = [NG / n for n in ('Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5')] + sorted((NG / 'Experts').glob('*.ex5')) + sorted((NG / 'Sets').glob('*.set'))
    B1.BL.save(NG / 'Checksums.json', {str(p.relative_to(NG)).replace(chr(92), '/'): sha(p) for p in paths}); print('Built no guard Aggressive Top EAs,', len(entries), 'EAs', flush=True)
