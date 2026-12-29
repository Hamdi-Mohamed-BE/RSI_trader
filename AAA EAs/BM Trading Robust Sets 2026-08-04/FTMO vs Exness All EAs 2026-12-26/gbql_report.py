"""Owner 2026-12-28 "explain how the gold breakout works and show its graph since 2020 + PF, win rate etc".
Gold Breakout QL as installed (v1.30 Together, package EX5 + inputs) on FTMO XAUUSD prices with FTMO swaps (native-swap/gold-breakout-ql, Model 1, $100k, 0.5%),
FTMO commission $6 / lot round trip, weekend / holiday flat cut (profile rule), R from the initial 5 ATR stop. Exness run (native/gold-breakout-ql-EXNESS) = thin reference line.
Window 2020-01-01 -> 2026-12-15.
2026-12-28 data check (gold2021_check.py + spike count): FTMO gold Jan-Sep 2021 has 1,376 M1 bars > $3 outside Dukascopy's range (2022: 57) -> FTMO 2021 is bad data.
MAIN line = FTMO prices with 2021 replaced by the same EA on Dukascopy 2021 gold (FTMO Out Of Sample .../native1720/gold-breakout-ql-D21, FTMO commission). -> GBQL_REPORT.json, graphs/GBQL_SINCE_2020.png"""
import json, statistics
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
import native_streams as NS
BD, H, UTC = NS.BD, NS.H, timezone.utc
BD.T0 = datetime(2019, 12, 31, 23, tzinfo=UTC).timestamp(); BD.T1 = datetime(2026, 12, 14, 23, tzinfo=UTC).timestamp()


def lane_d21():
    import os
    W = BD.load('wf', NS.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W.HOL = W.windows(range(2019, 2028))
    a = np.fromfile(NS.Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS/XAUUSD_duka2021_m1.bin', dtype=NS.DT); BR = {'XAUUSD': (a['t'].astype(np.int64), a['c'])}
    pos0 = BD.positions; T = (BD.T0, BD.T1); BD.T0 = datetime(2021, 1, 3, 23, tzinfo=UTC).timestamp(); BD.T1 = datetime(2021, 12, 31, 23, tzinfo=UTC).timestamp()
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = 'XAUUSD'
        return P
    BD.positions = positions; nm = '../../FTMO Out Of Sample 2018-2019 2026-12-27/native1720/gold-breakout-ql-D21'; BD.NAME = {nm: 'gold-breakout-ql-a'}
    cs, st, _ = BD.lane(nm, W, BR); BD.positions = pos0; BD.T0, BD.T1 = T
    for c in cs: c['unit_commission'] -= 6.0
    return cs, st


def lane(feed):
    W = BD.load('wf', NS.B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W.HOL = W.windows(range(2019, 2028))
    pos0 = BD.positions
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = NS.CANON[p['sym']]
        return P
    BD.positions = positions
    nm = '../native-swap/gold-breakout-ql' if feed == 'FTMO' else 'gold-breakout-ql-EXNESS'; BD.NAME = {nm: 'gold-breakout-ql-a'}
    cs, st, _ = BD.lane(nm, W, NS.bars(feed)); BD.positions = pos0
    com = 6.0 if feed == 'FTMO' else -statistics.median([c['unit_commission'] for c in json.loads((NS.B / 'Best 1-Step Add Range Breakout 2026-12-26/INPUTS-STD_SW_EMA3.json').read_text())['candidates'] if c['symbol'] == 'XAUUSD'])
    for c in cs: c['unit_commission'] -= com
    return cs, st


def stats(cs):
    r = np.array([BD.R(c) for c in cs]); eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    days = (BD.T1 - BD.T0) / 86400; win = r[r > 0]; loss = r[r < 0]
    yr = defaultdict(float); yn = defaultdict(int); side = defaultdict(lambda: [0, 0.0]); ex = defaultdict(lambda: [0, 0.0])
    for c, v in zip(cs, r):
        y = datetime.fromtimestamp(c['op'], UTC).year; yr[y] += v; yn[y] += 1; side[c['side']][0] += 1; side[c['side']][1] += v
        h = datetime.fromtimestamp(c['cl'], UTC); tp = c.get('tp') or 0
        k = 'target hit' if tp and abs(c['close_price'] - tp) < 0.05 else ('20:45 UTC daily close / weekend flat' if (h.hour, h.minute) >= (20, 40) or c.get('source_forced_close_epoch') else ('stop / trailing stop: profit' if v > 0 else 'stop / trailing stop: loss'))
        ex[k][0] += 1; ex[k][1] += v
    pct = 1.0
    for v in r: pct *= 1 + 0.005 * v
    mo = defaultdict(float)
    for c, v in zip(cs, r): mo[datetime.fromtimestamp(c['op'], UTC).strftime('%Y-%m')] += v
    return dict(trades=len(r), trades_per_month=round(len(r) / (days / 30.44), 1), trades_per_day=round(len(r) / (days * 5 / 7), 2), R=round(float(r.sum()), 1),
                pct_at_05_compounding=round((pct - 1) * 100, 1), PF=round(float(win.sum() / -loss.sum()), 2), win_pct=round(100 * len(win) / len(r), 1),
                avg_win_R=round(float(win.mean()), 3), avg_loss_R=round(float(loss.mean()), 3), payoff=round(float(win.mean() / -loss.mean()), 2), avg_R=round(float(r.mean()), 3),
                best_R=round(float(r.max()), 2), worst_R=round(float(r.min()), 2), max_closed_dd_R=round(dd, 1), positive_months=f"{sum(v > 0 for v in mo.values())}/{len(mo)}",
                per_year={y: dict(trades=yn[y], R=round(yr[y], 1)) for y in sorted(yr)}, sides={k: dict(trades=v[0], R=round(v[1], 1)) for k, v in side.items()},
                exits={k: dict(trades=v[0], R=round(v[1], 1)) for k, v in sorted(ex.items())}), r


def main():
    out = {}; curves = {}; L = {}
    for feed in ('FTMO', 'EXNESS'): L[feed] = lane(feed)
    d21, st21 = lane_d21(); y21 = lambda c: datetime.fromtimestamp(c['op'], UTC).year == 2021
    L['FTMO_FIX2021'] = (sorted([c for c in L['FTMO'][0] if not y21(c)] + [c for c in d21 if y21(c)], key=lambda c: c['op']), dict(L['FTMO'][1], dukascopy_2021=st21))
    for feed in ('FTMO_FIX2021', 'FTMO', 'EXNESS'):
        cs, st = L[feed]; s, r = stats(cs); s['transform'] = st; out[feed] = s; curves[feed] = ([datetime.fromtimestamp(c['cl'], UTC) for c in cs], np.cumsum(r)); print(feed, json.dumps(s))
    T0 = BD.T0; BD.T0 = datetime(2022, 1, 2, 23, tzinfo=UTC).timestamp(); out['FTMO_2022_on'], _ = stats([c for c in L['FTMO'][0] if c['op'] >= BD.T0]); BD.T0 = T0; print('FTMO 2022 on', json.dumps(out['FTMO_2022_on']))
    (H / 'GBQL_REPORT.json').write_text(json.dumps(out, indent=1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    f = out['FTMO_FIX2021']; fig, (a, b) = plt.subplots(2, 1, figsize=(13, 8.2), gridspec_kw=dict(height_ratios=[3, 1.25]), dpi=140)
    t, e = curves['EXNESS']; a.plot(t, e, color='#9aa3ad', lw=1.1, label=f"Exness prices (reference): {out['EXNESS']['R']:+.1f}R, PF {out['EXNESS']['PF']}")
    t, e = curves['FTMO']; a.plot(t, e, color='#c0392b', lw=1.0, ls='--', label=f"FTMO prices as exported (bad 2021 gold data): {out['FTMO']['R']:+.1f}R, PF {out['FTMO']['PF']}")
    a.axvspan(datetime(2021, 1, 1, tzinfo=UTC), datetime(2021, 10, 1, tzinfo=UTC), color='#c0392b', alpha=0.06, lw=0); a.text(datetime(2021, 1, 20, tzinfo=UTC), 0.04, 'FTMO gold data bad Jan-Sep 2021\n(price spikes) -> Dukascopy used', transform=a.get_xaxis_transform(), va='bottom', fontsize=8, color='#c0392b')
    t, e = curves['FTMO_FIX2021']; a.plot(t, e, color='#c8901a', lw=2.2, label=f"FTMO prices, 2021 from Dukascopy: {f['R']:+.1f}R, PF {f['PF']}")
    pk = np.maximum.accumulate(e); a.fill_between(t, e, pk, color='#c8901a', alpha=0.12, lw=0)
    for y in range(2021, 2027): a.axvline(datetime(y, 1, 1, tzinfo=UTC), color='#ddd', lw=0.8, zorder=0)
    a.axhline(0, color='#888', lw=0.6); a.set_ylabel('Cumulative R (1R = 0.5% risk)'); a.legend(loc='upper left', bbox_to_anchor=(0.0, 1.0), frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
    a.set_title(f"Gold Breakout (Gold Channel Breakout), XAUUSD M30, 1 Jan 2020 - 14 Dec 2026, as installed\n{f['trades']:,} trades ({f['trades_per_month']}/month, {f['trades_per_day']}/day)  |  "
                f"win {f['win_pct']}%  |  avg win {f['avg_win_R']:+.2f}R / avg loss {f['avg_loss_R']:+.2f}R  |  max drawdown {f['max_closed_dd_R']}R  |  green months {f['positive_months']}", fontsize=10.5)
    for s in ('top', 'right'): a.spines[s].set_visible(False); b.spines[s].set_visible(False)
    ys = sorted(f['per_year']); v = [f['per_year'][y]['R'] for y in ys]; bars = b.bar([str(y) for y in ys], v, color=['#c8901a' if x > 0 else '#c0392b' for x in v], width=0.6)
    for bb, x, y in zip(bars, v, ys): b.text(bb.get_x() + bb.get_width() / 2, x + (0.6 if x >= 0 else -2.2), f"{x:+.1f}R\n{f['per_year'][y]['trades']} tr", ha='center', fontsize=8.5)
    b.axhline(0, color='#888', lw=0.6); b.set_ylabel('R per year'); b.set_ylim(min(0, min(v)) - 4, max(v) + 6)
    a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    fig.text(0.01, 0.005, 'FTMO commission \\$6/lot round trip + FTMO swaps; weekend / holiday flat; MT5 Model 1 bars. 2021 = Dukascopy gold (FTMO 2021 gold has spikes: 1,376 M1 bars > \\$3 off). Backtest, not a forecast.', fontsize=7.5, color='#666')
    fig.tight_layout(rect=(0, 0.02, 1, 1)); (H / 'graphs').mkdir(exist_ok=True); fig.savefig(H / 'graphs' / 'GBQL_SINCE_2020.png')


if __name__ == '__main__': main()
