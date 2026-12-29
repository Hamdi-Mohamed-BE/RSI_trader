"""Owner 2026-12-29: per-year graph since 2020 + best / worst year, month, week, day, trade for the Live profile (12 EAs and 13 = + Nasdaq 5M), 0.5% risk, $10k from 2020-01-01,
same engine and rules as study2.py. Period returns from the CLOSED balance at period boundaries (UTC; weeks Mon-Sun). -> EXTREMES.json, graphs_nas/5_PER_YEAR_12_vs_13.png"""
import gzip, json, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study as S, study2 as S2  # noqa: E402
UTC = timezone.utc; dt = lambda t: datetime.fromtimestamp(int(t), UTC)  # noqa: E731
KEYS = {'year': lambda d: d.strftime('%Y'), 'month': lambda d: d.strftime('%Y-%m'), 'week': lambda d: (d - timedelta(days=d.weekday())).strftime('week of %Y-%m-%d'), 'day': lambda d: d.strftime('%Y-%m-%d %a')}


def periods(rt, rb, key):
    """closed balance at the end of each period vs the end of the previous one (start $10k)."""
    out = {}; prev = 10000.0; last = None; lab = None
    for t, b in zip(rt, rb):
        k = KEYS[key](dt(t))
        if k != lab:
            if lab is not None: out[lab] = (prev, last); prev = last
            lab = k
        last = b
    out[lab] = (prev, last)
    return {k: dict(start=round(a), end=round(b), usd=round(b - a), pct=round((b / a - 1) * 100, 2)) for k, (a, b) in out.items() if abs(b - a) > 1e-6}


def main():
    L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text()); res = {}
    for tag, roster in (('12 EAs', SEL['chosen']), ('13 EAs (+ Nasdaq 5M)', SEL['chosen'] + ['nasdaq-5m-candle-momentum'])):
        tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01}); cands = sorted([c for k in roster for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op'])
        cs, o = S2.hist(cands, tier, S.T0, 'FIX05', 1.0, record=True); rt, rb = o[7], o[8]; r = {'final': round(o[0]), 'max_eq_dd_pct': round(o[1] * 100, 1), 'low_equity': round(o[2])}
        for key in KEYS:
            P = periods(rt, rb, key); srt = sorted(P.items(), key=lambda kv: kv[1]['pct'])
            r[key] = dict(best=dict(period=srt[-1][0], **srt[-1][1]), worst=dict(period=srt[0][0], **srt[0][1]), n=len(P), positive=round(sum(v['pct'] > 0 for v in P.values()) / len(P), 3))
            if key == 'year': r['years'] = P
        pnl = o[10]; tr = [(p, c) for p, c in zip(pnl, cs) if p != 0]
        bt = max(tr, key=lambda x: x[0]); wt = min(tr, key=lambda x: x[0]); f = lambda x: dict(usd=round(float(x[0])), R=round(S.R(x[1]), 2), ea=x[1]['ea'], symbol=x[1]['symbol'],  # noqa: E731
                                                                                            side=x[1]['side'], opened=dt(x[1]['op']).strftime('%Y-%m-%d %H:%M'), closed=dt(x[1]['cl'] or x[1]['op']).strftime('%Y-%m-%d %H:%M'))
        rs = [S.R(c) for c in cands]; br = int(np.argmax(rs)); wr = int(np.argmin(rs))
        r['trade'] = dict(best_usd=f(bt), worst_usd=f(wt), best_R=dict(R=round(rs[br], 2), ea=cands[br]['ea'], opened=dt(cands[br]['op']).strftime('%Y-%m-%d')),
                          worst_R=dict(R=round(rs[wr], 2), ea=cands[wr]['ea'], opened=dt(cands[wr]['op']).strftime('%Y-%m-%d')))
        res[tag] = r; print(tag, json.dumps({k: v for k, v in r.items() if k != 'years'}), flush=True)
    (H / 'EXTREMES.json').write_text(json.dumps(res, indent=1, default=lambda o: o.item()))
    G = H / 'graphs_nas'; G.mkdir(exist_ok=True); fig, ax = plt.subplots(figsize=(12, 5.5)); tags = list(res); yrs = list(res[tags[0]]['years']); w = 0.38
    for j, (tg, col) in enumerate(zip(tags, ('#9aa5b1', '#2a6fdb'))):
        v = [res[tg]['years'][y]['pct'] for y in yrs]; x = np.arange(len(yrs)) + (j - 0.5) * w
        ax.bar(x, v, w, color=col, label=f"{tg}: $10k -> ${res[tg]['final']:,}, max DD {res[tg]['max_eq_dd_pct']}%")
        for xi, vi in zip(x, v): ax.annotate(f'{vi:+.0f}%', (xi, vi), ha='center', va='bottom', fontsize=8, color='#1f2328')
    ax.set_xticks(np.arange(len(yrs))); ax.set_xticklabels([y + (' (to 19 Dec)' if y == '2026' else '') for y in yrs]); ax.axhline(0, color='#6e7781', lw=0.8)
    ax.set_title('Live profile 0.5% - return per calendar year, compounding from $10k on 1 Jan 2020 (Exness)', loc='left', fontsize=12, fontweight='bold')
    ax.set_ylabel('% per year'); ax.grid(True, axis='y', color='#e6e8eb'); ax.spines[['top', 'right']].set_visible(False); ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(G / '5_PER_YEAR_12_vs_13.png', dpi=130); plt.close(fig)


if __name__ == '__main__': main()
