"""Graphs + tables for the Live Profile 10K study (after study.py). -> graphs/*.png, PROFILE.json (per-EA contribution, yearly %, monthly), MC_CURVES (pick scheme).
python report.py"""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sim, study  # noqa: E402
import os
ADD = [x for x in os.environ.get('LIVE_ADD', '').split(',') if x]; SUF = '_NAS' if ADD else ''
UTC = timezone.utc; SUF += ('_' + os.environ['LIVE_PICK']) if os.environ.get('LIVE_PICK') else ''; G = H / ('graphs' + SUF.lower()); G.mkdir(exist_ok=True)
INK, MUTED, GRID = '#1f2328', '#6e7781', '#e6e8eb'
CAT = ['#2a6fdb', '#e07a1f', '#2e9e6a', '#c0392b', '#8e5cc4', '#1f9bb3', '#b8860b', '#d4508a', '#5b6b7a', '#7aa13d', '#a0522d', '#3b4cc0', '#999999', '#008080']
dt = lambda t: datetime.fromtimestamp(int(t), UTC)  # noqa: E731
R = study.R
import os as _o
_P = _o.environ.get('LIVE_PICK', 'FIX05')
LBL = {'FIX05': 'fixed 0.5%', 'FIX1': 'fixed 1%', 'DDL': 'dynamic 3% -> 1% (DDL)', 'FIX3': 'fixed 3%'}; LBL[_P] = 'LIVE PROFILE ' + LBL[_P]


def style(ax, title, ylabel):
    ax.set_title(title, loc='left', fontsize=12, color=INK, fontweight='bold'); ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(True, color=GRID, lw=0.8); ax.spines[['top', 'right']].set_visible(False); ax.tick_params(colors=MUTED)


def daily(rt, rb, re):
    d = (rt // 86400); last = np.r_[np.nonzero(np.diff(d))[0], len(d) - 1]
    lo = np.minimum.reduceat(re, np.r_[0, last[:-1] + 1]); return rt[last], rb[last], re[last], lo


def main():
    L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); S = json.loads((H / 'EA_STATS.json').read_text())
    RS = json.loads((H / 'RESULTS.json').read_text()); chosen, tier = RS['chosen'] + ADD, dict(RS['tier'], **{k: 0.01 for k in ADD}); pick = os.environ.get('LIVE_PICK', 'FIX05'); study.SCHEMES.append('FIX05')  # gate pick FIX05; owner 2026-12-29 chose DDL
    cands = sorted([c for k in chosen for c in L[k] if study.T0 <= c['op'] < study.T1], key=lambda c: c['op']); prof = dict(pick=pick)
    # 1. per-EA cumulative R since 2020 (all 26, chosen bold)
    fig, ax = plt.subplots(figsize=(13, 7))
    order = sorted(S, key=lambda k: -(S[k]['all'].get('R') or 0))
    for i, k in enumerate(order):
        cs = sorted(L[k], key=lambda c: c['cl'] or c['op']); x = [dt(c['cl'] or c['op']) for c in cs]; y = np.cumsum([R(c) for c in cs])
        on = k in chosen; ax.plot(x, y, lw=1.8 if on else 0.8, color=CAT[chosen.index(k) % len(CAT)] if on else '#c8ccd1', alpha=1 if on else 0.8, zorder=3 if on else 1)
        if on: ax.annotate(f'{k} {y[-1]:+.0f}R', (x[-1], y[-1]), xytext=(4, 0), textcoords='offset points', fontsize=8, color=INK, va='center')
    style(ax, 'Every EA alone on Exness since 2020 (cumulative R, weekend flat) - colour = chosen for the Live profile', 'R'); ax.axhline(0, color=MUTED, lw=0.8)
    fig.tight_layout(); fig.savefig(G / '1_EA_CUMULATIVE_R.png', dpi=130); plt.close(fig)
    # 2. history paths
    curves = {}
    for tag, t0 in (('from_2024', study.T24), ('from_2020', study.T0)):
        for s in dict.fromkeys((pick, 'FIX05', 'FIX1', 'DDL', 'FIX3')):
            cs, o = study.hist(cands, tier, t0, s, record=True); curves[(tag, s)] = (cs, o)
    for tag, t0, title in (('from_2024', study.T24, f'Live profile{" + Nasdaq 5M" if ADD else ""} $10k from 1 Jan 2024 (Exness)'), ('from_2020', study.T0, f'Live profile{" + Nasdaq 5M" if ADD else ""} $10k from 1 Jan 2020 (Exness)')):
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(13, 8), sharex=True, gridspec_kw=dict(height_ratios=[3, 1]))
        for j, s in enumerate(dict.fromkeys([pick, 'FIX05', 'FIX1', 'FIX3', 'DDL'])):
            cs, o = curves[(tag, s)]; t, b, e, lo = daily(o[7], o[8], o[9]); x = [dt(v) for v in t]
            col = '#c0392b' if s == pick else ['#2a6fdb', '#e07a1f', '#8e5cc4', '#2e9e6a'][j - 1]; a1.plot(x, e, lw=2.2 if s == pick else 1.0, color=col, label=f'{LBL[s]}: ${o[0]:,.0f}, max DD {o[1]*100:.1f}%')
            pk = np.maximum.accumulate(e); a2.plot(x, (e / pk - 1) * 100, lw=1.6 if s == pick else 0.8, color=col)
        a1.set_yscale('log'); a1.axhline(10000, color=MUTED, lw=0.8); a1.legend(frameon=False, fontsize=9, loc='upper left')
        style(a1, title + ' - floating equity, log scale', '$'); style(a2, 'Drawdown from equity peak', '%')
        fig.tight_layout(); fig.savefig(G / f'2_PROFILE_{tag.upper()}.png', dpi=130); plt.close(fig)
    # yearly % (pick, from 2020) + per-EA contribution (pick, from 2024 and 2020)
    for tag, sc in [(a, b) for a in ('from_2020', 'from_2024') for b in dict.fromkeys((pick, 'FIX05', 'FIX1', 'DDL', 'FIX3'))]:
        cs, o = curves[(tag, sc)]; t, b, e, lo = daily(o[7], o[8], o[9]); yrs = {}
        for y in range(2020 if tag == 'from_2020' else 2024, 2027):
            m = np.array([dt(v).year == y for v in t])
            if not m.any(): continue
            i0 = np.argmax(m); prev = b[i0 - 1] if i0 > 0 else 10000.0; end = b[np.nonzero(m)[0][-1]]
            pk = np.maximum.accumulate(e[m]); yrs[y] = dict(start=round(prev), end=round(end), pct=round((end / prev - 1) * 100, 1), max_eq_dd=round(float(((pk - e[m]) / pk).max()) * 100, 1),
                                                         low_equity=round(float(lo[m].min())))
        pnl = o[10]; per = defaultdict(lambda: dict(trades=0, usd=0.0, wins=0, gp=0.0, gl=0.0))
        for c, p in zip(cs, pnl):
            if p == 0 and c['op'] >= study.T1: continue
            q = per[c['ea']]; q['trades'] += p != 0; q['usd'] += p; q['wins'] += p > 0; q['gp'] += max(p, 0); q['gl'] += -min(p, 0)
        per = {k: dict(trades=v['trades'], usd=round(v['usd']), win=round(v['wins'] / max(v['trades'], 1), 3), PF=round(v['gp'] / v['gl'], 2) if v['gl'] else None) for k, v in per.items()}
        allp = [p for p in pnl if p != 0]
        prof[f'{tag} {sc}'] = dict(final=round(o[0]), max_eq_dd=round(o[1] * 100, 1), low_equity=round(o[2]), max_bal_dd=round(o[3] * 100, 1), trades=len(allp), win=round(np.mean([p > 0 for p in allp]), 3),
                         PF=round(sum(p for p in allp if p > 0) / -sum(p for p in allp if p < 0), 2), years=yrs, per_ea=per)
    fig, ax = plt.subplots(figsize=(11, 5)); y = prof[f'from_2020 {pick}']['years']
    xs = list(y); v = [y[k]['pct'] for k in xs]; ax.bar([str(k) for k in xs], v, color=['#2e9e6a' if q >= 0 else '#c0392b' for q in v], width=0.6)
    for i, q in enumerate(v): ax.annotate(f'{q:+.0f}%\nDD {y[xs[i]]["max_eq_dd"]:.0f}%', (i, q), ha='center', va='bottom' if q >= 0 else 'top', fontsize=9, color=INK)
    style(ax, f'Live profile ({pick}) - return per calendar year (compounding from $10k on 1 Jan 2020)', '% per year'); ax.axhline(0, color=MUTED, lw=0.8)
    fig.tight_layout(); fig.savefig(G / '3_PROFILE_PER_YEAR.png', dpi=130); plt.close(fig)
    # 4. MC fan (pick, 156 weeks, BASE and STRESS)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)
    for ax, stress in zip(axes, (False, True)):
        rng = np.random.default_rng(study.SEED + 156 + stress); base = sim.base_events(cands, mark_step=3); ur, net, tr = study.arrays(cands, tier)
        wk = np.array([(c['op'] - study.MON0) // study.WK for c in cands]); nw = int((study.T1 - study.MON0) // study.WK); by = [np.nonzero(wk == w)[0] for w in range(nw)]
        grid = np.arange(0, 157) * study.WK; P = []; worst = None
        for p in range(study.NPATH):
            src = rng.integers(0, nw, 156); idx = np.concatenate([by[w] for w in src]); sh = np.concatenate([np.full(len(by[w]), (j - w) * study.WK, np.int64) for j, w in enumerate(src)])
            ev = sim.gather(base, idx, sh); n = len(idx)
            drop = (rng.random(n) < 0.10) if stress else np.zeros(n, np.bool_); cost = rng.uniform(0, 0.10, n) if stress else np.zeros(n)
            o = sim.run(*ev, ur[idx], net[idx], tr[idx], cost, drop, study.SCHEMES.index(pick), 10000.0, study.CAP, study.DAYSTOP, True, study.MAXRISK)
            rt = o[7] - study.MON0; q = np.searchsorted(rt, grid, 'right') - 1; curve = np.where(q >= 0, o[9][np.maximum(q, 0)], 10000.0); P.append(curve)
            if worst is None or o[0] < worst[0]: worst = (o[0], curve)
        P = np.array(P); xw = np.arange(157) / 52.18
        for lo_, hi_, al in ((1, 99, 0.12), (5, 95, 0.2), (25, 75, 0.3)):
            ax.fill_between(xw, np.percentile(P, lo_, 0), np.percentile(P, hi_, 0), color='#2a6fdb', alpha=al, lw=0, label=f'p{lo_}-p{hi_}')
        ax.plot(xw, np.median(P, 0), color='#2a6fdb', lw=2, label='median'); ax.plot(xw, worst[1], color='#c0392b', lw=1.4, label=f'worst of {study.NPATH}: ${worst[0]:,.0f}')
        ax.set_yscale('log'); ax.axhline(10000, color=MUTED, lw=0.8); ax.legend(frameon=False, fontsize=8, loc='upper left')
        style(ax, f'Monte Carlo 3 years, {pick}, {"STRESS: -10% trades, +0-0.10R cost" if stress else "BASE"}', '$ equity (log)'); ax.set_xlabel('years', color=MUTED)
        prof[f'mc_curve_{"stress" if stress else "base"}'] = dict(median_end=round(float(np.median(P[:, -1]))), p5_end=round(float(np.percentile(P[:, -1], 5))), worst_end=round(worst[0]))
    fig.tight_layout(); fig.savefig(G / '4_MONTE_CARLO.png', dpi=130); plt.close(fig)
    (H / f'PROFILE{SUF}.json').write_text(json.dumps(prof, indent=1, default=lambda o: o.item()))
    print('REPORT OK')


if __name__ == '__main__': main()
