"""Owner 2026-12-30: "compare live profile to best 16 return and DD on 1%". Live Profile (Packages/Live13, 13 EAs) vs Best Plus 16 (Packages/BestPlus16, 15 charts, as installed
2026-12-29), both on EXNESS prices (Live Profile 10K lanes, 2020-01-01 -> 2026-12-19, weekend flat, Exness commission), Live Profile 10K engine: every trade 1% of the closed
balance (FIX1), $2,500 max per trade, 9% open-risk cap, 6% daily stop (the Live Profile installer rules, applied to BOTH so only the roster differs); history from 2020 and 2024,
3-year Monte Carlo BASE / STRESS (same seeds). -> VS_PLUS16.json, graphs/VS_PLUS16.png"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; L10 = B / 'Live Profile 10K 2026-12-29'; UTC = timezone.utc
sys.path.insert(0, str(L10)); import study as S, study2 as S2, lanes as LN  # noqa: E402
S2.VARIANTS = [('FIX1', 1.0)]
import os
NG = os.environ.get('NOGUARD') == '1'   # owner 2026-12-30: "compare the profiles with no guard ... don't use it": no $2,500 cap, no open-risk cap, no daily stop
if NG: S.CAP, S.DAYSTOP, S.MAXRISK = 1e9, 1e9, 1e18
SUF = '_NOGUARD' if NG else ''
P = B / '_00 Live profiles/Packages'
R = {n: [e['key'] for e in json.loads((P / p / 'Package.json').read_text(encoding='utf-8-sig'))['entries']] for n, p in (('Live Profile (13)', 'Live13'), ('Best Plus 16 (15 charts)', 'BestPlus16'))}


def main():
    L = json.loads(gzip.open(L10 / 'lanes.json.gz', 'rt', encoding='utf-8').read()); out = {}
    for tag, roster in R.items():
        tier = {k: 0.01 for k in roster}; cands = sorted([c for k in roster for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op']); cl = sorted(cands, key=lambda c: c['cl'] or c['op'])
        yrs = {}
        for c in cands: y = datetime.fromtimestamp(c['op'], UTC).year; yrs[y] = round(yrs.get(y, 0) + LN.BD.R(c), 1)
        o = out[tag] = dict(roster=roster, R_2020=LN.stats(cl, S.T0, S.T1), R_2024=LN.stats(cl, S.T24, S.T1), years=yrs, history={}, curves={})
        for t0, ht in ((S.T0, 'from_2020'), (S.T24, 'from_2024')):
            cs, r = S2.hist(cands, tier, t0, 'FIX1', 1.0, record=True)
            o['history'][ht] = dict(final=round(r[0]), ret_pct=round(100 * (r[0] / 10000 - 1), 1), max_eq_dd=round(100 * r[1], 1), low_equity=round(r[2]), max_bal_dd=round(100 * r[3], 1), trades=r[4], skipped=r[5])
            n = int(np.count_nonzero(r[7])); o['curves'][ht] = dict(t=r[7][:n:50].tolist(), bal=np.round(r[8][:n:50], 2).tolist(), eq=np.round(r[9][:n:50], 2).tolist())
        o['mc'] = {k: S2.mc(cands, tier, 156, st, S.SEED + 156 + st)['FIX1'] for k, st in (('BASE', False), ('STRESS', True))}
        print(tag, o['R_2020'], o['history'], {k: {a: v[a] for a in ('final_median', 'dd_median', 'dd_p95', 'dd_worst', 'final_worst')} for k, v in o['mc'].items()}, flush=True)
    (H / f'VS_PLUS16{SUF}.json').write_text(json.dumps(out))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    matplotlib.rcParams['text.parse_math'] = False; C = ['#1f5fa8', '#d9822b']
    fig, axs = plt.subplots(2, 2, figsize=(18, 11))
    for i, (tag, o) in enumerate(out.items()):
        cs = sorted([c for k in o['roster'] for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['cl'] or c['op']); eq = np.cumsum([LN.BD.R(c) for c in cs])
        s = o['R_2020']; axs[0, 0].plot([datetime.fromtimestamp(c['cl'] or c['op'], UTC) for c in cs], eq, color=C[i], lw=2,
                                         label=f"{tag}: {s['trades']} trades ({s['per_month']}/mo), {s['R']:+.0f}R, win {100 * s['win']:.1f}%, PF {s['PF']}, max DD {s['maxDD_R']}R")
        for ax, ht in ((axs[0, 1], 'from_2020'), (axs[1, 0], 'from_2024')):
            c = o['curves'][ht]; h = o['history'][ht]
            ax.plot([datetime.fromtimestamp(t, UTC) for t in c['t']], c['eq'], color=C[i], lw=1.8, label=f"{tag}: $10k -> ${h['final']:,} ({h['ret_pct']:+,.0f}%), max DD {h['max_eq_dd']}% (equity), low ${h['low_equity']:,}")
    axs[0, 0].set_title('Cumulative R (each EA 1R per trade, no compounding), Exness 2020 -> 2026', fontsize=10.5); axs[0, 0].legend(fontsize=8.5, frameon=False, loc='upper left')
    for ax, t in ((axs[0, 1], '$10k from 2020 at 1% per trade (log)'), (axs[1, 0], '$10k from 2024 at 1% per trade (log)')):
        ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'${v:,.0f}')); ax.set_title(t + (' - NO caps, NO daily stop (no guard)' if NG else ' - $2,500 max per trade, 9% open-risk cap, 6% daily stop'), fontsize=10.5)
        ax.legend(fontsize=8.5, frameon=False, loc='upper left')
    ax = axs[1, 1]; labs = ['MC 3y median\nmax DD %', 'MC 3y p95\nmax DD %', 'MC STRESS p95\nmax DD %', 'MC STRESS\nworst DD %']; x = np.arange(4); w = .38
    for i, (tag, o) in enumerate(out.items()):
        v = [100 * o['mc']['BASE']['dd_median'], 100 * o['mc']['BASE']['dd_p95'], 100 * o['mc']['STRESS']['dd_p95'], 100 * o['mc']['STRESS']['dd_worst']]
        ax.bar(x + (i - .5) * w, v, w - .02, color=C[i], label=tag)
        for a, b in zip(x + (i - .5) * w, v): ax.text(a, b + 1, f'{b:.0f}', ha='center', fontsize=9)
    ax.set_xticks(x, labs); ax.legend(fontsize=9, frameon=False); ax.set_title('Monte Carlo drawdown at 1% (2,000 three-year paths)', fontsize=10.5)
    for a in axs.ravel(): a.grid(alpha=.25)
    fig.suptitle('Live Profile (13 EAs) vs Best Plus 16 (15 charts) - Exness prices, 1% risk per trade, ' + ('NO guard / no account caps' if NG else 'same account rules'), fontsize=13); fig.tight_layout(); fig.savefig(H / 'graphs' / 'VS_PLUS16.png', dpi=95)


if __name__ == '__main__': main()
