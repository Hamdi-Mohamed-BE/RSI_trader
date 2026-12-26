"""Chart for the QuantLab reproduction (find_ql.py). -> QL_REPRO.png"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('fq', H / 'find_ql.py'); src = (H / 'find_ql.py').read_text(encoding='utf-8').split('out = {}')[0]; G = {'__file__': str(H / 'find_ql.py'), '__name__': 'x'}; exec(src, G)
led, A = G['led'], G['A']
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md


def series(k, base, adaptive, nospread):
    L = led(k); R = np.array([x['R'] for x in L]); D = np.array([x['d'] for x in L]); t = [datetime.fromtimestamp(x['t'], timezone.utc) for x in L]
    if nospread: R = R + np.array([A[np.searchsorted(A[:, 0], x['t'], 'right') - 1, 6] * 0.01 / x['d'] for x in L])
    f = np.ones(len(L))
    if adaptive: f[60:] = [min(2, max(0.5, D[i] / np.median(D[i - 60:i]))) for i in range(60, len(L))]
    b = 10000 * np.cumprod(1 + base * f * R); return t, b, np.cumsum(R)


fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 9), dpi=130, gridspec_kw=dict(height_ratios=[3, 2]))
lines = [('QL_TRAIL_SKIP', 0.0141, True, True, '#c0392b', '-', 'Their rules, trail - NO spread + adaptive 1.41% (= video setup)'),
         ('QL_CLOSE', 0.0129, True, True, '#8e44ad', '-', 'Their rules, close 15:55 - NO spread + adaptive 1.29% (= video setup)'),
         ('QL_TRAIL_SKIP', 0.01, False, False, '#e59866', '--', 'Their rules, trail - with CFD spread, fixed 1%'),
         ('QL_CLOSE', 0.01, False, False, '#bb8fce', '--', 'Their rules, close - with CFD spread, fixed 1%'),
         ('DION_1PCT', 0.01, False, False, '#2a6fdb', '-', 'OUR installed Nasdaq 5M (DI ON) - with spread, fixed 1%')]
for k, base, ad, ns, c, ls, lab in lines:
    t, b, r = series(k, base, ad, ns); a1.plot(t, b, color=c, ls=ls, lw=1.8, label=f'{lab}: ${b[-1]/1000:,.0f}k')
    if base == 0.01 and not ad: a2.plot(t, r, color=c, ls=ls, lw=1.6, label=f"{lab.split(' - ')[0]}: {r[-1]:+.0f}R ({len(r)} trades)")
end = datetime(2026, 12, 19, tzinfo=timezone.utc)
for v, c, lab in ((65000, '#c0392b', 'video: trail $65k'), (84000, '#8e44ad', 'video: close $84k')):
    a1.scatter([end], [v], s=90, marker='*', color=c, zorder=5); a1.annotate(lab, (end, v), xytext=(-110, 8), textcoords='offset points', color=c, fontsize=9)
a1.set_yscale('log'); a1.set_ylabel('Balance from $10,000 (log scale)'); a1.grid(alpha=0.25, which='both'); a1.legend(loc='upper left', fontsize=8.5, frameon=False)
a1.set_title('QuantLab Nasdaq 5-min momentum: their numbers reproduced on our data (native MT5 trades, USTEC from Jul 2019)', fontsize=11)
a2.axhline(0, color='#999', lw=0.8); a2.set_ylabel('Cumulative R (with spread, 1R = initial stop)'); a2.grid(alpha=0.25); a2.legend(loc='upper left', fontsize=8.5, frameon=False)
for a in (a1, a2): a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout(); fig.savefig(H / 'QL_REPRO.png'); print('ok')
