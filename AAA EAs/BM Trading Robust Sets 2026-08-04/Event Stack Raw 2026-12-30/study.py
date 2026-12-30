"""Event Stack raw (RULES.md). Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" -> RESULTS.json, BALANCE.png"""
import json, os, re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
import importlib.util
s = importlib.util.spec_from_file_location('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
a = np.fromfile(Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS/US100_hyb2020_m1.bin', dtype=DT)
T, O, SP = a['t'], a['o'], a['s'] * 0.01; TS = set(T.tolist())
START, END = date(2020, 1, 1), date(2026, 12, 19); NOTIONAL = 100000.0; SWAP = -7.10
FOMC = [date(int(x[:4]), int(x[4:6]), int(x[6:])) for x in re.findall(r'\d{8}', (B / 'FOMC Gold Presser EA 2026-12-15/EA/FomcDates.mqh').read_text().split('{')[1].split('}')[0])]


def at(d, minutes):
    e = W.ny_epoch(d, minutes); return e if e in TS else None


days = [START + timedelta(i) for i in range((END - START).days) if at(START + timedelta(i), 955) and at(START + timedelta(i), 570)]   # trading days with both 09:30 and 15:55 NY bars
idx = {d: i for i, d in enumerate(days)}
def prev_day(d): i = idx.get(d); return days[i - 1] if i else None
def next_day(d): i = idx.get(d); return days[i + 1] if i is not None and i + 1 < len(days) else None


def trade(leg, d_in, m_in, d_out, m_out):
    t0, t1 = at(d_in, m_in), at(d_out, m_out)
    if t0 is None or t1 is None or t1 <= t0: return None
    i0, i1 = np.searchsorted(T, t0), np.searchsorted(T, t1); px0 = O[i0] + SP[i0]; px1 = O[i1]; lots = NOTIONAL / px0
    nights = 0
    for dd in range(t0 // 86400, t1 // 86400):
        wd = (dd + 3) % 7; nights += 3 if wd == 4 else 1 if wd <= 3 else 0
    pnl = (px1 - px0) * lots + SWAP * lots * nights
    return dict(leg=leg, op=int(t0), cl=int(t1), entry=round(px0, 2), exit=round(px1, 2), points=round(px1 - px0, 2), R=pnl / (0.01 * NOTIONAL), nights=nights)


def opex_days():
    out = []
    for y in range(2020, 2027):
        for m in range(1, 13):
            d = date(y, m, 1); d += timedelta((4 - d.weekday()) % 7); d += timedelta(14)
            if d in idx: out.append(d)
            elif d - timedelta(1) in idx: out.append(d - timedelta(1))
    return [d for d in out if START < d < END]


def build():
    tr = []
    for f in FOMC:
        if f in idx and prev_day(f): tr.append(trade('E1 pre-FOMC night', prev_day(f), 955, f, 835))
    for x in opex_days():
        if prev_day(x): tr.append(trade('E2 options-expiry day', prev_day(x), 955, x, 955))
        if next_day(x): tr.append(trade('E3 day after expiry', next_day(x), 570, next_day(x), 955))
    wk = defaultdict(list)
    for d in days: wk[d.isocalendar()[:2]].append(d)
    weeks = sorted(wk)
    for i, k in enumerate(weeks):
        first, last = wk[k][0], wk[k][-1]; tr.append(trade('E4 Monday session', first, 570, first, 955))
        if i:
            pl = wk[weeks[i - 1]][-1]; c0, c1 = O[np.searchsorted(T, at(pl, 955))], O[np.searchsorted(T, at(last, 955))]
            if c1 < c0 and next_day(last): tr.append(trade('E5 weak-week-close rebound', last, 955, next_day(last), 955))
    return sorted([t for t in tr if t], key=lambda t: t['op'])


def stats(ts):
    r = np.array([t['R'] for t in ts]); e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)) if len(r) else 0
    months = (END - START).days / 30.4375; yrs = defaultdict(float); nq = defaultdict(float)
    for t in ts:
        y = datetime.fromtimestamp(t['op'], UTC).year; yrs[y] += t['R']; nq[y] += t['points'] * 20
    gl = -r[r < 0].sum()
    return dict(trades=len(r), per_month=round(len(r) / months, 2), per_day=round(len(r) / len(days), 3), R=round(float(r.sum()), 1), win=round(100 * float((r > 0).mean()), 1),
                PF=round(float(r[r > 0].sum() / gl), 2), avg_R=round(float(r.mean()), 3), maxDD_R=round(dd, 1), years_R={y: round(v, 1) for y, v in sorted(yrs.items())},
                positive_years=sum(1 for v in yrs.values() if v > 0), NQ_usd_per_contract_per_year={y: round(v) for y, v in sorted(nq.items())},
                NQ_usd_per_contract_avg_year=round(sum(nq.values()) / ((END - START).days / 365.25)))


def main():
    tr = build(); legs = sorted({t['leg'] for t in tr}); out = {l: stats([t for t in tr if t['leg'] == l]) for l in legs}; out['STACK (all 5)'] = stats(tr)
    for k, v in out.items(): print(f"{k:28s}", {x: v[x] for x in ('trades', 'per_month', 'R', 'win', 'PF', 'maxDD_R', 'positive_years', 'NQ_usd_per_contract_avg_year')}, v['years_R'], flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(dict(summary=out, trades=tr, fomc_used=[str(f) for f in FOMC if START <= f < END]), indent=1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    matplotlib.rcParams['text.parse_math'] = False
    fig, axs = plt.subplots(1, 2, figsize=(20, 7)); cols = ['#1f5fa8', '#d9822b', '#2e7d4f', '#8e44ad', '#c0392b']
    for c, l in zip(cols, legs):
        ts = [t for t in tr if t['leg'] == l]; v = out[l]
        axs[0].plot([datetime.fromtimestamp(t['cl'], UTC) for t in ts], np.cumsum([t['R'] for t in ts]), color=c, lw=1.7, label=f"{l}: {v['trades']} trades, {v['R']:+.1f}R, win {v['win']}%, PF {v['PF']}")
    v = out['STACK (all 5)']; axs[0].plot([datetime.fromtimestamp(t['cl'], UTC) for t in tr], np.cumsum([t['R'] for t in tr]), color='black', lw=2.4,
                                         label=f"STACK: {v['trades']} trades ({v['per_month']}/mo), {v['R']:+.1f}R, win {v['win']}%, PF {v['PF']}, DD {v['maxDD_R']}R")
    axs[0].legend(fontsize=8.5, frameon=False, loc='upper left'); axs[0].grid(alpha=.25); axs[0].set_ylabel('cumulative R (1R = 1% move on $100k)'); axs[0].set_title('Each event leg and the stack, US100 2020 -> 19 Dec 2026', fontsize=11)
    ys = list(v['years_R']); x = np.arange(len(ys)); axs[1].bar(x, [v['NQ_usd_per_contract_per_year'][y] / 1000 for y in ys], color=['#2e7d4f' if v['NQ_usd_per_contract_per_year'][y] > 0 else '#c0392b' for y in ys])
    for xi, y in zip(x, ys): axs[1].text(xi, v['NQ_usd_per_contract_per_year'][y] / 1000 + .5, f"{v['years_R'][y]:+.1f}R", ha='center', fontsize=9)
    axs[1].axhline(39, color='grey', ls='--'); axs[1].text(-.4, 40, 'reel claim: +$39k per year per contract', fontsize=9, color='grey')
    axs[1].set_xticks(x, ys); axs[1].set_ylabel('$k per NQ contract (points x $20, net of spread, no swap)'); axs[1].grid(axis='y', alpha=.25)
    axs[1].set_title(f"Stack per year: average ${v['NQ_usd_per_contract_avg_year']:,} per NQ contract per year (2026 to 19 Dec)", fontsize=11)
    fig.suptitle('Event Stack reconstruction (Conti reel; 5 long Nasdaq event legs from the papers) - RAW, MAIN rules only', fontsize=13); fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=90)


if __name__ == '__main__': main()
