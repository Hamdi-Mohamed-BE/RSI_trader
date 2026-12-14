"""2026-12-14/15: collect the Nasdaq DI ON / roster cut / website add-on results into UPDATE_RESULTS.json and draw the version comparison charts
for the Profile Book. Inputs: F1P-* / F1F-* (guarded + no-guard FTMO 1-Step sims), CURVES-* (5-year backtests), TABLE.json (add-one screen),
INPUTS-* streams (trade counts, correlation). Run from AAA EAs/EA store: uv run --with pandas --with numpy --with matplotlib python "<this>" """
import json
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt   # noqa: E702
H = Path(__file__).resolve().parent; B = H.parent; AF = B / 'Best 1-Step Audit Fixes 2026-12-11'; DI = B / 'Best 1-Step Nasdaq DI ON 2026-12-14'; RC = B / 'Best 1-Step Roster Cut 2026-12-14'
CH = B / 'Profile Book/out/charts'; CH.mkdir(parents=True, exist_ok=True)
J = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))   # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']   # noqa: E731
PLUS4 = ['3 Way Gold momentum (930930100)', 'XAU Squeeze', 'US100 Month-End Flow', 'FOMC gold (research, no EA yet)']
VERSIONS = [  # key, label, challenge stream / result, no-guard challenge result, funded result, curves key
    dict(key='CURRENT', label='Current (as installed, Nasdaq DI OFF)', ch=AF / 'F1P-A12-0.50.json', ng=H / 'F1P-CURNG-0.50.json', fu=AF / 'F1F-A13-0.50-REINSTALL.json', cs=AF / 'INPUTS-A12.json', curves='CURRENT'),
    dict(key='DION', label='Nasdaq DI ON (new default)', ch=DI / 'F1P-A12_ON-0.50.json', ng=None, fu=DI / 'F1F-A13_ON-0.50-REINSTALL.json', cs=DI / 'INPUTS-A12_ON.json', curves='DION'),
    dict(key='C11', label='Current minus Selective ORB (11)', ch=RC / 'F1P-C11-0.50.json', ng=None, fu=RC / 'F1F-F11-0.50-REINSTALL.json', cs=RC / 'INPUTS-C11.json', curves=None),
    dict(key='C9', label='Minus Selective, RSI VWAP, 3 Way Gold (9)', ch=RC / 'F1P-C9-0.50.json', ng=None, fu=RC / 'F1F-F9-0.50-REINSTALL.json', cs=RC / 'INPUTS-C9.json', curves=None),
    dict(key='ADD3', label='Minus Selective + FOMC gold, Turnaround Tue, ORB VP', ch=H / 'F1P-ADD3-0.50.json', ng=None, fu=None, cs=H / 'INPUTS-ADD3.json', curves=None),
    dict(key='N0', label='DI ON, minus Selective (base)', ch=H / 'F1P-CN0-0.50.json', ng=H / 'F1P-CN0NG-0.50.json', fu=H / 'F1F-FN0-0.50-REINSTALL.json', cs=H / 'INPUTS-CN0.json', curves=None),
    dict(key='N4', label='DI ON base + 4', ch=H / 'F1P-CN4-0.50.json', ng=None, fu=H / 'F1F-FN4-0.50-REINSTALL.json', cs=H / 'INPUTS-CN4.json', curves='N4'),
    dict(key='N5V', label='DI ON base + 4 + ORB Volume Profile', ch=H / 'F1P-CN5V-0.50.json', ng=None, fu=H / 'F1F-FN5V-0.50-REINSTALL.json', cs=H / 'INPUTS-CN5V.json', curves='N5V'),
    dict(key='N8', label='DI ON base + all 8', ch=H / 'F1P-CN8-0.50.json', ng=H / 'F1P-CN8NG-0.50.json', fu=H / 'F1F-FN8-0.50-REINSTALL.json', cs=H / 'INPUTS-CN8.json', curves='N8')]


def chal(p):
    if not p or not Path(p).exists(): return None
    d = J(p); m, h = d['mc'], d['hist']
    return dict(mc={k: m[k] for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')},
                hist={w: dict(pass_180=h[w]['pass_180'], breach=h[w]['breach']) for w in ('all', 'dev', 'val', 'oos')})


def fund(p):
    if not p or not Path(p).exists(): return None
    d = J(p); m, h = d['mc'], d['hist']
    return dict(mc=dict(lost_12=m['ended_by_12m'], lost_36=m['ended_by_36m'], per_month=m['monthly_income_while_alive_median'], total_median=m['income_total_median'],
                        total_mean=m['income_total_mean'], median_life=m.get('median_days_to_end')), hist=dict(lost_12=h['ended_by_12m'], per_month=h['monthly_income_while_alive_median'], total_median=h['income_total_median']))


def curve_stats(v):
    days = v['days']; ks = sorted(days); y0, y1 = date.fromisoformat(ks[0]), date.fromisoformat(ks[-1]); months = (y1 - y0).days / 30.44; wd = (y1 - y0).days * 5 / 7
    net = [t['net'] for t in v['trades']]; gp = sum(x for x in net if x > 0); gl = -sum(x for x in net if x < 0)
    prev = 1e5; best = (0, ''); worst = (0, ''); n3 = 0; pk = fpk = 1e5; cdd = fdd = 0
    for d in ks:
        x = days[d]; base = 1e5 if v['guard'] else prev; r = (x['eq'] - prev) / base * 100
        if r > best[0]: best = (r, d)
        if r < worst[0]: worst = (r, d)
        n3 += r <= -3; prev = x['eq']
        pk = max(pk, x['bal']); cdd = max(cdd, (pk - x['bal']) / (1e5 if v['guard'] else pk) * 100)
        fpk = max(fpk, x['eq']); fdd = max(fdd, (fpk - x['min_eq']) / (1e5 if v['guard'] else fpk) * 100)
    return dict(trades=len(net), per_month=len(net) / months, per_day=len(net) / wd, end_balance=v['end_balance'], withdrawn=v['withdrawn'], total=v['end_balance'] + v['withdrawn'] - 1e5,
                pf=gp / gl, win=sum(x > 0 for x in net) / len(net), closed_dd=cdd, float_dd=fdd, best=best, worst=worst, days_3=n3,
                first_touch=(v['touches'][0]['day'], v['touches'][0]['kind']) if v['touches'] else None, touches=len(v['touches']))


def corr(path):
    d = J(path)['candidates']; df = pd.DataFrame([dict(ea=c['ea'], day=pd.to_datetime(c['cl'] or c['op'], unit='s').normalize(), R=R(c)) for c in d])
    D = df.pivot_table(index='day', columns='ea', values='R', aggfunc='sum').reindex(pd.bdate_range(df.day.min(), df.day.max())).fillna(0); M = D.resample('ME').sum()
    avg = lambda C: float(C.values[np.triu_indices_from(C.values, 1)].mean())   # noqa: E731
    tot = D.sum(axis=1); worst = tot.nsmallest(10)
    return dict(eas=D.shape[1], daily=avg(D.corr()), monthly=avg(M.corr()), losing_months=float((M.sum(axis=1) < 0).mean()), worst10_losing_eas=float((D.loc[worst.index] < 0).sum(axis=1).mean()),
                vs_rest={c: [float(D[c].corr(tot - D[c])), float(M[c].corr(M.sum(axis=1) - M[c]))] for c in D})


def main():
    out = dict(versions=[], curves={}, screen=J(H / 'TABLE.json'), plus4=PLUS4, corr_current=corr(AF / 'INPUTS-A13.json'), corr_n8=corr(H / 'INPUTS-FN8.json'))
    for v in VERSIONS:
        cs = J(v['cs'])['candidates']
        out['versions'].append(dict(key=v['key'], label=v['label'], eas=len({c['ea'] for c in cs}), trades=len(cs), r=sum(R(c) for c in cs), challenge=chal(v['ch']), challenge_noguard=chal(v['ng']), funded=fund(v['fu'])))
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=150); cols = {'CURRENT': '#111827', 'DION': '#2563eb', 'N4': '#0b8a63', 'N5V': '#d97706', 'N8': '#b91c1c'}
    lab = {'CURRENT': 'Current', 'DION': 'DI ON', 'N4': 'DI ON + 4', 'N5V': 'DI ON + 5', 'N8': 'DI ON + 8'}
    for k in cols:
        c = J(H / f'CURVES-{k}.json')
        for (name, v) in c.items():
            g = v['guard']; s = curve_stats(v); out['curves'][f"{k}-{'guard' if g else 'noguard'}"] = s
            ks = sorted(v['days']); x = [datetime.fromisoformat(d) for d in ks]; y = [v['days'][d]['eq'] for d in ks]
            ax = axes[0 if g else 1]; ax.plot(x, [(t - 1e5) / 1e3 for t in y] if g else y, color=cols[k], lw=1.1 if k != 'CURRENT' else 1.6, label=lab[k])
    axes[0].set_title('With guard: total made incl. rewards ($k)', fontsize=7.5, loc='left'); axes[1].set_title('No guard: account equity (log scale)', fontsize=7.5, loc='left'); axes[1].set_yscale('log')
    for ax in axes:
        ax.tick_params(labelsize=6); ax.grid(color='#e5e7eb', lw=0.5)
        for s in ('top', 'right'): ax.spines[s].set_visible(False)
    axes[0].legend(fontsize=6, frameon=False); fig.tight_layout(); fig.savefig(CH / 'update_versions_equity.png'); plt.close(fig)
    (H / 'UPDATE_RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print('written', len(out['versions']), 'versions', len(out['curves']), 'curves')


if __name__ == '__main__': main()
