"""Owner 2026-12-28 "do we have the best version of gold breakout?". The installed package EX5 (Best1Step gold-breakout-ql, v1.30) run with INPUT-ONLY variants, each alone,
native Model 1, $100k, 0.5% of balance, 150 ms, on FTMO gold (XAUUSD.ftm2, FTMO swaps) 2020-01-01 -> 2026-12-19 and on Dukascopy gold 2021 (XAUUSD.d21; FTMO 2021 gold is bad data).
Variants (all other inputs = installed):
  TOG   installed: buy stop at the 150 h high AND sell stop at the 150 h low, a fill cancels the other, no direction / D1 filter
  LONG  pipeline pick A (2026-12-03 optimisation): InpTogether false, long only, D1 SMA20 trend filter
  BOTH  2026-12-10 deployment before Together: InpTogether false, both sides, 144 h direction + D1 SMA20 trend filter per side
  DIR   InpTogether false, both sides, 144 h direction only (no D1 filter)
  REEL  raw QuantLab reel version C (v1.00 values: 72 / 210 bars, stop 3.9 ATR, target 4.2 ATR, trail 2.5 immediate, no day cap, no D1)
Then gbv.py stats -> lanes (FTMO $6/lot commission, weekend / holiday flat, R from the initial stop), STATS.json, graphs/VERSIONS.png;
gbv.py sims [workers] -> profile sims (Current 12 / Steady 12 FTMO streams NAT_FS_*, gold-breakout lane swapped), SIMS.json.  Run from AAA EAs/EA store."""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; P = B / '_00 Live profiles/Packages'; FX = B / 'FTMO vs Exness All EAs 2026-12-26'
VAR = {'TOG': {}, 'LONG': dict(InpTogether='false', InpSide='1', InpD1Trend='true'), 'BOTH': dict(InpTogether='false', InpSide='0', InpD1Trend='true'),
       'DIR': dict(InpTogether='false', InpSide='0', InpD1Trend='false'),
       'REEL': dict(InpTogether='false', InpSide='0', InpD1Trend='false', InpDirBars='72', InpChannelBars='210', InpStopATR='3.9', InpTargetATR='4.2', InpMaxPerDay='0')}
T = {'F0': dict(InpFirstEntryHour='0'), 'F3': dict(InpFirstEntryHour='3'), 'F6': dict(InpFirstEntryHour='6'), 'F8': dict(InpFirstEntryHour='8'),
     'L12': dict(InpLastEntryHour='12'), 'L16': dict(InpLastEntryHour='16'), 'L18': dict(InpLastEntryHour='18'),
     'M1': dict(InpMaxPerDay='1'), 'M2': dict(InpMaxPerDay='2'), 'M0': dict(InpMaxPerDay='0'),
     'X16': dict(InpFlatHour='16', InpLastEntryHour='16'), 'X18': dict(InpFlatHour='18', InpLastEntryHour='18')}   # 2026-12-28 timing (PLAN_TIMING.md), on top of installed
VAR.update(T)
FEEDS = {'FT': ('XAUUSD.ftm2', '2020.01.01', '2026.12.19'), 'D21': ('XAUUSD.d21', '2021.01.04', '2022.01.01')}


def run(only):
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    e = [x for x in json.loads((P / 'Best1Step/Package.json').read_text(encoding='utf-8-sig'))['entries'] if x['key'] == 'gold-breakout-ql'][0]
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOAll'; dest.mkdir(parents=True, exist_ok=True)
    fn = 'gold-breakout-ql.ex5'; shutil.copy2(P / 'Best1Step' / e['expert'], dest / fn)
    for v, ov in VAR.items():
        if only and v not in only: continue
        for feed, (sym, a, z) in FEEDS.items():
            name = f'{v}-{feed}'; final = H / 'native' / name
            if (final / 'trades.json.gz').exists(): continue
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false'); inp.update(ov)
            b.CONFIG.update(model=1, end_date=z, periods={'p': a}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=21600,
                            period='M30', expert_dir='CalyxFTMOAll', expert_file=fn, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(x) for k, x in inp.items()}}})
            try: b.run_case(sym, name, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            t = H / 'native' / f'nw-{sym}-{name}-p'
            if t.exists(): shutil.move(str(t), str(final))
            print('DONE', name, flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:])
