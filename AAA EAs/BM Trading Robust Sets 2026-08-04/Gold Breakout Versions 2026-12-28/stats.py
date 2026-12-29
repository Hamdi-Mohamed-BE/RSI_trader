"""gbv stats: lanes per version = FTMO gold (XAUUSD.ftm2) except 2021 = Dukascopy (XAUUSD.d21), FTMO commission $6/lot RT, weekend / holiday flat, R from the initial stop
(same lane() as FTMO vs Exness All EAs/gbql_report.py). Windows: all 2020-01-01 -> 2026-12-14; dev to 2023-11-28 / val to 2024-11-28 / OOS after (2026-12-03 optimisation split);
FTMO-only 2022+. -> STATS.json, INPUTS-LANE-<V>.json (gitignored), graphs/VERSIONS.png"""
import importlib.util, json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; FX = H.parent / 'FTMO vs Exness All EAs 2026-12-26'; sys.path.insert(0, str(FX)); UTC = timezone.utc
import gbql_report as G
NS, BD = G.NS, G.BD
VARS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['TOG', 'LONG', 'BOTH', 'DIR', 'REEL']; OUTF = sys.argv[2] if len(sys.argv) > 2 else 'STATS.json'; ts = lambda *a: datetime(*a, tzinfo=UTC).timestamp()


def lane(nm, bars, t0, t1):
    W = BD.load('wf', NS.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W.HOL = W.windows(range(2019, 2028))
    pos0 = BD.positions; T = (BD.T0, BD.T1); BD.T0, BD.T1 = t0, t1
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = 'XAUUSD'
        return P
    BD.positions = positions; BD.NAME = {nm: 'gold-breakout-ql-a'}
    try: cs, st, _ = BD.lane(nm, W, bars)
    finally: BD.positions = pos0; BD.T0, BD.T1 = T
    for c in cs: c['unit_commission'] -= 6.0
    return cs


def main():
    a = np.fromfile(Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=NS.DT); D21 = {'XAUUSD': (a['t'].astype(np.int64), a['c'])}
    FT = NS.bars('FTMO'); out = {}; curves = {}
    y21 = lambda c: datetime.fromtimestamp(c['op'], UTC).year == 2021
    for v in VARS:
        ft = lane(f'../../Gold Breakout Versions 2026-12-28/native/{v}-FT', FT, ts(2019, 12, 31, 23), ts(2026, 12, 14, 23))
        d = lane(f'../../Gold Breakout Versions 2026-12-28/native/{v}-D21', D21, ts(2021, 1, 3, 23), ts(2021, 12, 31, 23))
        cs = sorted([c for c in ft if not y21(c)] + [c for c in d if y21(c)], key=lambda c: c['op']); (H / f'INPUTS-LANE-{v}.json').write_text(json.dumps(cs, separators=(',', ':')))
        o = {}
        for w, (x, y) in {'all 2020-2026': (ts(2019, 12, 31, 23), ts(2026, 12, 14, 23)), 'dev 2020-2023-11': (ts(2019, 12, 31, 23), ts(2023, 11, 28)), 'val 2023-11 to 2024-11': (ts(2023, 11, 28), ts(2024, 11, 28)),
                          'OOS 2024-11 to 2026-12': (ts(2024, 11, 28), ts(2026, 12, 14, 23)), 'FTMO only 2022-2026': (ts(2022, 1, 2, 23), ts(2026, 12, 14, 23))}.items():
            T = (BD.T0, BD.T1); BD.T0, BD.T1 = x, y; s, _ = G.stats([c for c in cs if x <= c['op'] < y]); BD.T0, BD.T1 = T
            o[w] = {k: s[k] for k in ('trades', 'trades_per_month', 'trades_per_day', 'R', 'pct_at_05_compounding', 'PF', 'win_pct', 'avg_win_R', 'avg_loss_R', 'avg_R', 'max_closed_dd_R', 'positive_months')}
            if w.startswith('all'): o['per_year'] = {y: s['per_year'][y]['R'] for y in s['per_year']}; o['sides'] = s['sides']
        o['R_per_DD'] = round(o['all 2020-2026']['R'] / o['all 2020-2026']['max_closed_dd_R'], 2); out[v] = o
        r = np.cumsum([BD.R(c) for c in cs]); curves[v] = ([datetime.fromtimestamp(c['cl'], UTC) for c in cs], r)
        print(v, json.dumps(o['all 2020-2026']), o['R_per_DD'], o['per_year'], flush=True)
    (H / OUTF).write_text(json.dumps(out, indent=1))
    if OUTF != 'STATS.json': return
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    col = {'TOG': '#c8901a', 'LONG': '#2a6fdb', 'BOTH': '#1e9e6a', 'DIR': '#8e6bbf', 'REEL': '#9aa3ad'}
    lab = {'TOG': 'Installed: both stops together', 'LONG': 'Long only + D1 trend (pipeline pick)', 'BOTH': 'Both sides + direction + D1 trend', 'DIR': 'Both sides + direction, no D1', 'REEL': 'Raw reel version'}
    fig, ax = plt.subplots(figsize=(13, 7), dpi=140)
    for v in VARS:
        t, e = curves[v]; s = out[v]['all 2020-2026']
        ax.plot(t, e, color=col[v], lw=2.4 if v == 'TOG' else 1.5, label=f"{lab[v]}: {s['R']:+.1f}R, PF {s['PF']}, {s['trades_per_month']}/month, max DD {s['max_closed_dd_R']}R")
    for y in range(2021, 2027): ax.axvline(datetime(y, 1, 1, tzinfo=UTC), color='#e5e5e5', lw=0.8, zorder=0)
    for x, tt in ((datetime(2023, 11, 28, tzinfo=UTC), 'validation'), (datetime(2024, 11, 28, tzinfo=UTC), 'out of sample')): ax.axvline(x, color='#888', ls=':', lw=1); ax.text(x, 0.02, ' ' + tt, transform=ax.get_xaxis_transform(), fontsize=8, color='#666')
    ax.axhline(0, color='#888', lw=0.6); ax.set_ylabel('Cumulative R (1R = 0.5% risk)'); ax.legend(loc='upper left', frameon=False, fontsize=9)
    ax.set_title('Gold Breakout versions, XAUUSD M30, 2020 - 14 Dec 2026, same EX5, inputs only\nFTMO prices (2021 = Dukascopy), FTMO commission + swaps, weekend / holiday flat', fontsize=11)
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    fig.tight_layout(); (H / 'graphs').mkdir(exist_ok=True); fig.savefig(H / 'graphs' / 'VERSIONS.png')


if __name__ == '__main__': main()
