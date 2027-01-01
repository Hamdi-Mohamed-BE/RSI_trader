"""Decision = NO_IMPROVEMENT (search.py). Diagnostics after the decision (labelled): walk-forward over the pass-A space (3 y / 1 y pre-OOS, plateau pick, 2,000 blind runs),
ledgers + year tables for raw both / raw long-only / pass-A finalist 1, graph. -> GATES.json, YEARS.json, OPTIMIZATION.png"""
import itertools, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import engine as E, search as S
sys.path.insert(0, str(H.parents[1] / 'Calyx Research Pipeline')); import robustness as rb
UTC = timezone.utc
A = list(itertools.product(range(3), range(3), range(len(S.PAIRS)), range(3), range(3), range(4))); idx = {a: i for i, a in enumerate(A)}
folds = rb.rolling_folds(E.ep('2020-01-01'), E.ep('2024-12-27'))
W = np.array([[f[0], f[1]] for f in folds] + [[f[2], f[3]] for f in folds]); nf = len(folds)
st = E.run_wstats([S.row(a, S.RAW_B) for a in A], W)
def tval(n, s, q):
    with np.errstate(all='ignore'):
        m = s / n; v = (q - n * m * m) / (n - 1); return np.where(n >= 30, m / np.sqrt(v / n), -np.inf)
chosen = []; elig_sets = []
for f in range(nf):
    t = tval(*st[:, f].T); sc = np.full(len(A), -np.inf)
    for i, a in enumerate(A):
        if t[i] == -np.inf: continue
        g = [t[i]] + [t[idx[n]] for n in S.nb_a(a) if t[idx[n]] != -np.inf]; sc[i] = np.mean(g)
    chosen.append(int(np.argmax(sc))); elig_sets.append(np.flatnonzero(sc > -np.inf))
def chain(picks):
    n = sum(st[p, nf + f, 0] for f, p in enumerate(picks)); s = sum(st[p, nf + f, 1] for f, p in enumerate(picks)); q = sum(st[p, nf + f, 2] for f, p in enumerate(picks))
    m = s / n; return s, m / np.sqrt((q - n * m * m) / (n - 1) / n)
real_s, real_t = chain(chosen); rng = np.random.default_rng(20261111)
blind = np.array([chain([int(rng.choice(e)) for e in elig_sets])[1] for _ in range(2000)])
p = (np.sum(blind >= real_t) + 1) / 2001
wf = dict(folds=[dict(train=[datetime.fromtimestamp(x, UTC).strftime('%Y-%m-%d') for x in fo[:2]], test=[datetime.fromtimestamp(x, UTC).strftime('%Y-%m-%d') for x in fo[2:]],
                      choice=S.row(A[c], S.RAW_B), test_trades=int(st[c, nf + k, 0]), test_R=round(float(st[c, nf + k, 1]), 2)) for k, (fo, c) in enumerate(zip(folds, chosen))],
          chained_R=round(float(real_s), 2), chained_t=round(float(real_t), 3), p_value=round(float(p), 4), verdict='PASS' if real_s > 0 and p <= 0.10 else 'FAIL')
print('walk-forward', wf, flush=True)
VERS = {'Raw both sides': E.RAW, 'Raw long only': np.r_[E.RAW[:4], 1, E.RAW[5:]],
        'Best structure (pass A #1, failed validation)': np.array(json.load(open(H / 'SEARCH.json'))['passA']['select']['finalists'][0]['row'], dtype=float)}
def ystats(et, rv):
    if len(rv) == 0: return dict(trades=0)
    eq = np.cumsum(rv); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); return dict(trades=int(len(rv)), R=round(float(rv.sum()), 1),
           PF=round(float(rv[rv > 0].sum() / -rv[rv < 0].sum()), 2) if (rv < 0).any() else None, win=round(100 * float((rv > 0).mean()), 1), dd=round(dd, 1))
YEARS = {}; LED = {}
for nm, cfg in VERS.items():
    et, rv, cv, sv, xt, dist, *_ = E.run_ledger(cfg); LED[nm] = (et, rv); y = np.array([datetime.fromtimestamp(t, UTC).year for t in et]); rows = {}
    for yr in range(2020, 2027):
        m = y == yr; s_ = ystats(et[m], rv[m]); mo = 12 if yr < 2026 else 11.85
        if s_['trades']: s_['per_month'] = round(s_['trades'] / mo, 1); s_['per_day'] = round(s_['trades'] / mo / 21.74, 2)
        rows[str(yr)] = s_
    rows['ALL'] = ystats(et, rv); rows['ALL']['per_month'] = round(len(et) / 83.85, 1); rows['ALL']['per_day'] = round(len(et) / 83.85 / 21.74, 2)
    rows['dev'], rows['val'], rows['oos'] = [ystats(et[(et >= a) & (et < b)], rv[(et >= a) & (et < b)]) for a, b in E.WIN[:3]]
    YEARS[nm] = rows; print(nm, rows['ALL'], flush=True)
(H / 'GATES.json').write_text(json.dumps(dict(decision='NO_IMPROVEMENT_AT_VALIDATION (keep raw)', walk_forward_passA_diagnostic=wf), indent=1, default=str), encoding='utf-8')
(H / 'YEARS.json').write_text(json.dumps(YEARS, indent=1), encoding='utf-8')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
fig, (ax, bx) = plt.subplots(2, 1, figsize=(13, 9), dpi=140, gridspec_kw=dict(height_ratios=[3, 1.3]))
col = {'Raw both sides': '#2a6fdb', 'Raw long only': '#1f9e6e', 'Best structure (pass A #1, failed validation)': '#d9822b'}
for nm, (et, rv) in LED.items():
    t = [datetime.fromtimestamp(x, UTC) for x in et]; e = np.cumsum(rv); a = YEARS[nm]['ALL']
    ax.plot(t, e, color=col[nm], lw=1.8, label=f"{nm}: {a['R']:+.1f}R, PF {a['PF']}, {a['trades']} trades ({a['per_month']}/month), max DD {a['dd']}R")
for x, lab in ((E.ep('2023-12-27'), 'validation'), (E.ep('2024-12-27'), 'out of sample')):
    ax.axvline(datetime.fromtimestamp(x, UTC), color='#999', ls='--', lw=0.8); ax.text(datetime.fromtimestamp(x, UTC), ax.get_ylim()[1] * 0.97, ' ' + lab, fontsize=8.5, color='#666', va='top')
ax.axhline(0, color='#888', lw=0.6); ax.set_ylabel('Cumulative R (1R = initial stop)'); ax.legend(loc='upper left', fontsize=8.5, frameon=False)
ax.set_title('BTC prior-day high / low breakout on FTMO BTC prices (spread + 0.032%/side commission), 2020 -> 2026-12-26', fontsize=11)
yrs = list(range(2020, 2027)); wdt = 0.27
for k, nm in enumerate(LED):
    vals = [YEARS[nm][str(y)].get('R', 0) for y in yrs]; bx.bar(np.arange(len(yrs)) + (k - 1) * wdt, vals, wdt, color=col[nm])
    for xi, v in enumerate(vals): bx.text(xi + (k - 1) * wdt, v + (2 if v >= 0 else -2), f'{v:+.0f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=7)
bx.set_xticks(range(len(yrs))); bx.set_xticklabels([str(y) for y in yrs[:-1]] + ['2026 (to Dec 26)']); bx.axhline(0, color='#888', lw=0.6); bx.set_ylabel('R per year')
for a_ in (ax, bx):
    for s_ in ('top', 'right'): a_.spines[s_].set_visible(False)
ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout(); fig.savefig(H / 'OPTIMIZATION.png'); print('saved')
