"""2026-12-14 owner: new Best 1-Step profile WITH and WITHOUT the guard - results, best / worst days, two equity charts and the
equity of every EA. Input = CURVES.json (curves.py). Both versions risk 0.5% of the CURRENT balance per trade.
  guard    = FTMO 1-Step funded account $100k, guard as installed, rewards withdrawn every 14 days (the guard re-bases), account keeps
             trading after an FTMO limit touch (each touch = the real account would be lost; counted).
  no guard = one ordinary account $100k (e.g. Exness), compounding, no withdrawals, no FTMO limits (days that WOULD break FTMO are counted).
Writes AUDIT2_RESULTS.json + charts in Profile Book/out/charts. In-sample replay of the native tester ledgers, not a forecast.
Run from AAA EAs/EA store: uv run --with pandas --with numpy --with matplotlib --with tzdata python "<this>" """
import json
from collections import defaultdict
from datetime import datetime, timezone, date
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt   # noqa: E402

H = Path(__file__).resolve().parent; BASE = H.parent
CH = BASE / 'Profile Book' / 'out' / 'charts'; CH.mkdir(parents=True, exist_ok=True)
PRG = ZoneInfo('Europe/Prague'); C0 = 100000.0
LABEL = {'A13-guard': 'With guard (FTMO 1-Step funded, 13 EAs)', 'A13-noguard': 'No guard (normal account, 13 EAs)',
         'A12-guard': 'With guard, challenge roster (12 EAs, no Relative Strength)', 'A12-noguard': 'No guard, 12 EAs (no Relative Strength)'}
NAMES = {}


def pday(t): return datetime.fromtimestamp(t, timezone.utc).astimezone(PRG).date().isoformat()


def pf(x):
    g = sum(v for v in x if v > 0); l_ = -sum(v for v in x if v < 0)
    return round(g / l_, 3) if l_ > 0 else None


def dd(series):
    peak = -1e18; worst = 0.0; worst_pct = 0.0
    for v in series:
        peak = max(peak, v); worst = max(worst, peak - v); worst_pct = max(worst_pct, (peak - v) / peak if peak > 0 else 0)
    return round(worst, 2), round(100 * worst_pct, 2)


def analyse(key, c):
    tr = c['trades']; days = c['days']; ds = sorted(days)
    d0, d1 = date.fromisoformat(c['start']), date.fromisoformat(ds[-1])
    months = (d1 - d0).days / 30.4375; wdays = int(np.busday_count(d0, d1)) + 1
    nets = [t['net'] for t in tr]; total_end = days[ds[-1]]['bal']
    # daily: closed change of (balance + withdrawn), worst intraday equity vs the day's opening balance
    by_day = defaultdict(lambda: defaultdict(float)); cnt = defaultdict(int)
    for t in tr:
        d = pday(t['cl']); by_day[d][t['ea']] += t['net']; cnt[d] += 1
    rows = []; prev_bal = C0; prev_acct = C0
    for d in ds:
        x = days[d]; ch = x['bal'] - prev_bal; intr = x['min_eq'] - prev_bal
        rows.append(dict(day=d, closed=round(ch, 2), closed_pct=round(100 * ch / prev_acct, 3), low=round(intr, 2), low_pct=round(100 * intr / prev_acct, 3),
                         trades=cnt.get(d, 0), eas={k: round(v, 2) for k, v in sorted(by_day[d].items(), key=lambda kv: kv[1])}))
        prev_bal = x['bal']; prev_acct = x['bal'] - x['wd']
    act = [r for r in rows if r['trades'] or abs(r['closed']) > 0.005]
    top = lambda k, rev, n=5: [dict(r, eas=dict(list(r['eas'].items())[::-1][:3] if rev else list(r['eas'].items())[:3])) for r in sorted(act, key=lambda r: r[k], reverse=rev)[:n]]  # noqa: E731
    cdd = dd([days[d]['bal'] for d in ds])
    # floating DD: lowest equity of each day vs the highest closed total so far
    peak = -1e18; fw = 0.0; fwp = 0.0
    for d in ds:
        peak = max(peak, days[d]['bal']); fw = max(fw, peak - days[d]['min_eq']); fwp = max(fwp, (peak - days[d]['min_eq']) / peak)
    per = defaultdict(list)
    for t in tr: per[t['ea']].append(t)
    ea_rows = []
    for ea, ts in per.items():
        n = [t['net'] for t in ts]; dsum = defaultdict(float)
        for t in ts: dsum[pday(t['cl'])] += t['net']
        ea_rows.append(dict(ea=ea, trades=len(ts), per_month=round(len(ts) / months, 2), net=round(sum(n), 2), share=round(100 * sum(n) / sum(nets), 1),
                            pf=pf(n), win=round(100 * sum(v > 0 for v in n) / len(n), 1), best_day=round(max(dsum.values()), 2), worst_day=round(min(dsum.values()), 2)))
    ea_rows.sort(key=lambda r: -r['net'])
    years = defaultdict(float)
    for t in tr: years[pday(t['cl'])[:4]] += t['net']
    fdays = [r for r in rows if r['low_pct'] <= -3.0]
    return dict(key=key, label=LABEL[key], start=c['start'], end=ds[-1], months=round(months, 1), weekdays=wdays, trades=len(tr),
                per_month=round(len(tr) / months, 1), per_day=round(len(tr) / wdays, 2), net=round(total_end - C0, 2), end_balance=c['end_balance'],
                withdrawn=c.get('withdrawn', 0.0), pf=pf(nets), win=round(100 * sum(v > 0 for v in nets) / len(nets), 1),
                closed_dd=cdd[0], closed_dd_pct=round(100 * cdd[0] / C0, 2) if c['guard'] else cdd[1], float_dd=round(fw, 2),
                float_dd_pct=round(100 * fw / C0, 2) if c['guard'] else round(100 * fwp, 2), dd_basis='% of the $100k account size' if c['guard'] else '% of the highest balance',
                breach_episodes=episodes(c['touches']),
                green_days=sum(r['closed'] > 0 for r in act), red_days=sum(r['closed'] < 0 for r in act),
                best_closed=top('closed_pct', True), worst_closed=top('closed_pct', False), worst_low=top('low_pct', False),
                ftmo_touches=c['touches'], days_below_3pct=len(fdays), years={k: round(v, 2) for k, v in sorted(years.items())},
                eas=ea_rows, daily=rows)


def episodes(touch):
    out = []
    for t in touch:
        d = date.fromisoformat(t['day'])
        if out and (d - date.fromisoformat(out[-1]['last'])).days <= 14: out[-1]['last'] = t['day']; out[-1]['days'] += 1
        else: out.append(dict(first=t['day'], last=t['day'], days=1, kind=t['kind'], equity=t['equity']))
    return out


def money(v, _=None): return f'${v/1e6:.1f}M' if abs(v) >= 1e6 else f'${v/1e3:.0f}k'


def style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis='y', color='#dfeae6', lw=0.5); ax.tick_params(labelsize=7)


def equity(res, path, log=False):
    ds = [date.fromisoformat(r['day']) for r in res['daily']]
    c = CUR[res['key']]['days']; tot = [c[r['day']]['bal'] for r in res['daily']]; low = [c[r['day']]['min_eq'] for r in res['daily']]
    wd = [c[r['day']]['wd'] for r in res['daily']]
    fig, ax = plt.subplots(figsize=(7.4, 3.0), dpi=160)
    ax.fill_between(ds, low, tot, color='#b4232a', alpha=0.25, lw=0, label='Lowest equity of the day (open trades)')
    ax.plot(ds, tot, color='#0b8a63', lw=1.6, label='Balance + rewards withdrawn' if res['withdrawn'] else 'Balance (closed trades)')
    if res['withdrawn']:
        ax.plot(ds, wd, color='#5f7a73', lw=1.2, ls='--', label='Rewards withdrawn so far (before the 90% split)')
        ax.axhline(C0, color='#9ca3af', lw=0.6)
    if log: ax.set_yscale('log')
    ax.yaxis.set_major_formatter(plt.FuncFormatter(money)); style(ax)
    ax.set_title(res['label'] + (' - log scale' if log else ''), fontsize=8.5, loc='left'); ax.legend(fontsize=6.5, frameon=False, loc='upper left')
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def per_ea(res, path):
    tr = sorted(CUR[res['key']]['trades'], key=lambda t: t['cl']); eas = [r['ea'] for r in res['eas']]
    n = len(eas); cols = 4; rws = (n + cols - 1) // cols
    fig, axs = plt.subplots(rws, cols, figsize=(7.4, 1.75 * rws), dpi=160, sharex=True, sharey=True); axs = axs.ravel()
    for ax, ea in zip(axs, eas):
        ts = [t for t in tr if t['ea'] == ea]; x = [datetime.fromtimestamp(t['cl'], timezone.utc) for t in ts]; y = np.cumsum([t['net'] for t in ts])
        ax.plot(x, y, color='#0b8a63' if y[-1] >= 0 else '#b4232a', lw=1.1); ax.axhline(0, color='#9ca3af', lw=0.5)
        ax.set_title(f"{NAMES.get(ea, ea)}\n{money(y[-1])}", fontsize=6.0, loc='left'); style(ax); ax.tick_params(labelsize=5.5)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(money))
    for ax in axs[n:]: ax.axis('off')
    fig.suptitle(res['label'] + ' - cumulative net per EA (same scale in every panel)', fontsize=8, x=0.01, ha='left')
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


if __name__ == '__main__':
    CUR = json.loads((H / 'CURVES.json').read_text(encoding='utf-8'))
    book = json.loads((BASE / 'Profile Book' / 'book.json').read_text(encoding='utf-8'))
    pkg = json.loads((BASE / book['package_json']).read_text(encoding='utf-8')); lab = {e['slug']: e['label'] for e in pkg['entries']}
    for e in book['eas']: NAMES[e['stream_key']] = lab.get(e['slug'], e['slug'])
    out = {k: analyse(k, v) for k, v in CUR.items()}
    for k, log in (('A13-guard', False), ('A13-noguard', True)):
        equity(out[k], CH / f'audit2_equity_{k}.png', log); per_ea(out[k], CH / f'audit2_per_ea_{k}.png')
    sc = H.parent / '_00 Live profiles' / 'Best 1-Step' / 'parity' / 'step-checks'
    import re
    chk = []
    for line in json.loads((sc / 'STEP_CHECKS_GUARD2.json').read_text(encoding='utf-8')):
        mm = re.search(r'CHECK (\S+) (PASS|FAIL) \| (.*)', line)
        if mm and mm.group(1) not in [c['id'] for c in chk]: chk.append(dict(id=mm.group(1), result=mm.group(2), detail=mm.group(3).strip()))
    gb = json.loads((sc / 'STEP_CHECKS.json').read_text(encoding='utf-8')).get('gbql', {})
    desc = {'BASE': 'current build, no forced rejections', 'NEW': 'with the retry fix, no forced rejections',
            'OLD-INJ': 'old build, first order of every M30 bar forced to fail', 'NEW-INJ': 'retry fix, first order of every M30 bar forced to fail'}
    gbo = {k: dict(trades=v['trades'], net=v['net'], note=f"{desc.get(k, '')}; forced rejections {v.get('injected', 0):,}, retried {v.get('rejected_retry', 0):,}, market fallback {v.get('market_kept', 0)}")
           for k, v in gb.items()}
    out['step_checks'] = dict(guard=chk, gold_breakout=gbo)
    out['names'] = NAMES
    (H / 'AUDIT2_RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k in ('A13-guard', 'A13-noguard', 'A12-guard', 'A12-noguard'):
        r = out[k]; print(k, {x: r[x] for x in ('trades', 'per_month', 'per_day', 'net', 'withdrawn', 'pf', 'win', 'closed_dd_pct', 'float_dd_pct', 'days_below_3pct', 'closed_dd', 'float_dd')}, 'episodes', r['breach_episodes'])
        print('  best', [(b['day'], b['closed'], b['closed_pct']) for b in r['best_closed'][:3]], 'worst', [(b['day'], b['closed'], b['closed_pct']) for b in r['worst_closed'][:3]], 'low', [(b['day'], b['low_pct']) for b in r['worst_low'][:3]])
