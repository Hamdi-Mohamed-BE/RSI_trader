"""Same comparison as vs_plus16.py with the installed 1-3% drawdown ladder (DDL: 3% at the closed-balance high -> 1% at 15% below it). -> VS_PLUS16_DDL.json, graphs/VS_PLUS16_DDL.png"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import vs_plus16 as V  # noqa: E402
S, S2, LN = V.S, V.S2, V.LN; S2.VARIANTS = [('DDL', 1.0)]; UTC = timezone.utc


def main():
    L = json.loads(gzip.open(V.L10 / 'lanes.json.gz', 'rt', encoding='utf-8').read()); out = {}
    for tag, roster in V.R.items():
        tier = {k: 0.01 for k in roster}; cands = sorted([c for k in roster for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op']); o = out[tag] = dict(history={}, curves={})
        for t0, ht in ((S.T0, 'from_2020'), (S.T24, 'from_2024')):
            cs, r = S2.hist(cands, tier, t0, 'DDL', 1.0, record=True)
            o['history'][ht] = dict(final=round(r[0]), ret_pct=round(100 * (r[0] / 10000 - 1), 1), max_eq_dd=round(100 * r[1], 1), low_equity=round(r[2]), max_bal_dd=round(100 * r[3], 1), trades=r[4])
            n = int(np.count_nonzero(r[7])); o['curves'][ht] = dict(t=r[7][:n:50].tolist(), eq=np.round(r[9][:n:50], 2).tolist())
        o['mc'] = {k: S2.mc(cands, tier, 156, st, S.SEED + 156 + st)['DDL'] for k, st in (('BASE', False), ('STRESS', True))}
        print(tag, o['history'], {k: {a: v[a] for a in ('final_median', 'final_p5', 'final_worst', 'dd_median', 'dd_p95', 'dd_worst', 'low_equity_worst')} for k, v in o['mc'].items()}, flush=True)
    (H / f'VS_PLUS16_DDL{V.SUF}.json').write_text(json.dumps(out))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    matplotlib.rcParams['text.parse_math'] = False; C = ['#1f5fa8', '#d9822b']; fig, axs = plt.subplots(1, 3, figsize=(21, 6.2))
    for i, (tag, o) in enumerate(out.items()):
        for ax, ht in ((axs[0], 'from_2020'), (axs[1], 'from_2024')):
            c = o['curves'][ht]; h = o['history'][ht]
            ax.plot([datetime.fromtimestamp(t, UTC) for t in c['t']], c['eq'], color=C[i], lw=1.8, label=f"{tag}: ${h['final']:,} ({h['ret_pct']:+,.0f}%), max DD {h['max_eq_dd']}%, low ${h['low_equity']:,}")
    for ax, t in ((axs[0], '$10k from 2020, 1-3% ladder (log)'), (axs[1], '$10k from 2024, 1-3% ladder (log)')):
        ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'${v:,.0f}')); ax.set_title(t, fontsize=10.5); ax.legend(fontsize=8.5, frameon=False, loc='upper left'); ax.grid(alpha=.25)
    ax = axs[2]; labs = ['MC median\nmax DD %', 'MC p95\nmax DD %', 'STRESS p95\nmax DD %', 'STRESS\nworst DD %']; x = np.arange(4); w = .38
    for i, (tag, o) in enumerate(out.items()):
        v = [100 * o['mc']['BASE']['dd_median'], 100 * o['mc']['BASE']['dd_p95'], 100 * o['mc']['STRESS']['dd_p95'], 100 * o['mc']['STRESS']['dd_worst']]
        ax.bar(x + (i - .5) * w, v, w - .02, color=C[i], label=tag)
        for a, b in zip(x + (i - .5) * w, v): ax.text(a, b + 1, f'{b:.0f}', ha='center', fontsize=9)
    ax.set_xticks(x, labs); ax.legend(fontsize=9, frameon=False); ax.grid(axis='y', alpha=.25); ax.set_title('Monte Carlo drawdown, 1-3% ladder (2,000 three-year paths)', fontsize=10.5)
    fig.suptitle('Live Profile vs Best Plus 16 at the installed 1-3% drawdown ladder - Exness prices, ' + ('NO guard / no account caps' if V.NG else 'same account rules'), fontsize=13); fig.tight_layout(); fig.savefig(H / 'graphs' / 'VS_PLUS16_DDL.png', dpi=95)


if __name__ == '__main__': main()
