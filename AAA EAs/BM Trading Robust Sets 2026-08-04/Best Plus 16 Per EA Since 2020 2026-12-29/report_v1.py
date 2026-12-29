"""Owner 2026-12-29: "show the best plus 16 each EA return since 2020" + "in graph too" + "just show it from the data we have already no need to re run it".
Source = the Best Plus 16 profile stream used for its sims: Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD16.json (11,450 trades, 2020-01-01 -> 2026-12-15,
native Exness-price runs of the installed EAs, R from the initial stop, weekend / holiday flat applied, commissions included). Not FTMO prices. -> PER_EA.json, PER_EA_BARS.png, PER_EA_CURVES.png"""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; SRC = H.parent / 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD16.json'; UTC = timezone.utc
NAMES = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M Momentum', 'usdjpy-london-open-momentum': 'USDJPY London Open', 'ema3': 'Gold EMA3 Trend', 'us100-selective-orb-v3': 'US100 Selective ORB V3',
         'xau-rsi-vwap': 'XAU RSI VWAP', 'orb-volume-profile-volume-confirmed': 'Gold ORB VP Volume Confirmed', 'overnight-bias-orb': 'Overnight Bias ORB (US100)',
         'gold-breakout-ql-a': 'Gold Channel Breakout', 'twin-mom': 'Morning Momentum (US100)', 'usdjpy-gotobi': 'USDJPY Gotobi', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout',
         'donchian-scalper-xau': 'Gold Donchian Scalper', 'nq-box-b2': 'NQ Box B2 (US100)', 'btc-gold-breakout-ql': 'BTC Channel Breakout (weekdays)',
         'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily',
         'rel-strength': 'Nasdaq Relative Strength*', 'gold-nightfollow-b': 'Gold NightFollow B*'}
def R(c): return c['r'] if 'r' in c else (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
C = [c for c in json.loads(SRC.read_text())['candidates'] if c['cl'] is not None and c['cl'] > c['op']]   # drops the known zero-length trade usdjpy-breakout-daily|1451
# 2026-12-29 owner "add to the graph this new gold EA and nasdaq relative strength too" - NOT in Best Plus 16, shown next to it from existing data:
#  Relative Strength = lane 'rel-strength' of Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json (same method as the Plus 16 stream: Exness native, weekend flat, R from the initial stop), 2020 on;
#  Gold NightFollow stage B = native MT5 run (Gold NightFollow Optimization 2026-12-28/stageB/native: FTMO gold, 2021 from Dukascopy XAUUSD.d21), R from the 1.5% stop after $6/lot commission.
import gzip
X = [dict(c, ea='rel-strength') for c in json.loads((H.parent / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json').read_text())['candidates']
     if c['ea'] == 'rel-strength' and c['cl'] is not None and datetime(2020, 1, 1, tzinfo=UTC).timestamp() <= c['op'] < datetime(2026, 12, 15, tzinfo=UTC).timestamp()]
NB = H.parent / 'Gold NightFollow Optimization 2026-12-28/stageB/native'
NT = [t for t in json.loads(gzip.open(NB / 'nw-XAUUSD.ftm2-MAIN-all/trades.json.gz').read()) if not t['open_time'].startswith('2021')] + json.loads(gzip.open(NB / 'nw-XAUUSD.d21-MAIN-all/trades.json.gz').read())
def ep(x): return datetime.fromisoformat(x).replace(tzinfo=UTC).timestamp()
X += [dict(ea='gold-nightfollow-b', symbol='XAUUSD', op=ep(t['open_time']), cl=ep(t['close_time']), r=(t['net_profit'] - 6 * t['volume']) / (0.015 * t['open_price'] * 100 * t['volume']))
      for t in NT if t['open_time'] < '2026-12-15']
EXTRA = {'rel-strength', 'gold-nightfollow-b'}
T0, T1 = datetime(2020, 1, 1, tzinfo=UTC), datetime(2026, 12, 15, tzinfo=UTC); months = (T1 - T0).days / 30.4375; wdays = np.busday_count('2020-01-01', '2026-12-15')
def st(cs):
    r = np.array([R(c) for c in sorted(cs, key=lambda c: c['cl'])]); e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]))
    yr = {}
    for c in cs: y = datetime.fromtimestamp(c['op'], UTC).year; yr[y] = yr.get(y, 0) + R(c)
    last = [R(c) for c in cs if c['op'] >= datetime(2025, 12, 15, tzinfo=UTC).timestamp()]
    return dict(trades=len(r), per_month=round(len(r) / months, 1), per_day=round(len(r) / wdays, 2), R=round(float(r.sum()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2),
                win=round(100 * float((r > 0).mean()), 1), avgR=round(float(r.mean()), 3), ddR=round(dd, 1), years={y: round(v, 1) for y, v in sorted(yr.items())},
                last12m_R=round(sum(last), 1), last12m_trades=len(last), green_years=sum(v > 0 for v in yr.values()))
by = {}
for c in C + X: by.setdefault(c['ea'], []).append(c)
out = {k: dict(name=NAMES[k], symbol=v[0]['symbol'], in_profile=k not in EXTRA, **st(v)) for k, v in by.items()}; out = dict(sorted(out.items(), key=lambda kv: -kv[1]['R'])); tot = st(C)
(H / 'PER_EA.json').write_text(json.dumps(dict(source=str(SRC.name), profile=tot, eas=out, extra_note='* rel-strength (INPUTS-F13 lane) and gold-nightfollow-b (stage B native, FTMO gold + 2021 Dukascopy) are NOT in Best Plus 16'), indent=1))
COL = {'USTEC': '#2a78c8', 'XAUUSD': '#c9a227', 'USDJPY': '#d4572a', 'BTCUSD': '#7a5cc8'}
# bars
fig, ax = plt.subplots(figsize=(13, 9)); ks = list(out)[::-1]; y = np.arange(len(ks))
ax.barh(y, [out[k]['R'] for k in ks], color=[COL[out[k]['symbol']] for k in ks], hatch=['//' if k in EXTRA else '' for k in ks], edgecolor=['black' if k in EXTRA else 'none' for k in ks])
for i, k in enumerate(ks):
    o = out[k]; ax.text(o['R'] + 3, i, f"+{o['R']:.0f}R  PF {o['PF']:.2f}  {o['trades']} trades ({o['per_month']}/month)  DD {o['ddR']:.0f}R", va='center', fontsize=8.5)
ax.set_yticks(y); ax.set_yticklabels([out[k]['name'] for k in ks], fontsize=9); ax.set_xlim(0, max(o['R'] for o in out.values()) * 1.75); ax.grid(alpha=0.25, axis='x')
ax.set_xlabel('R since 2020 (1R = the trade\'s initial stop; 0.5% risk each)')
for s, c in COL.items(): ax.bar(0, 0, color=c, label={'USTEC': 'US100', 'XAUUSD': 'Gold', 'USDJPY': 'USDJPY', 'BTCUSD': 'BTC'}[s])
ax.bar(0, 0, color='white', edgecolor='black', hatch='//', label='* not in Best Plus 16 (shown for comparison)'); ax.legend(loc='lower right'); ax.set_title(f"Best Plus 16: each EA since 2020 (2020-01-01 -> 2026-12-15). Profile total +{tot['R']:.0f}R, {tot['trades']} trades ({tot['per_month']}/month), PF {tot['PF']:.2f}")
fig.tight_layout(); fig.savefig(H / 'PER_EA_BARS.png', dpi=110)
# curves, small multiples on one shared R scale
fig, axs = plt.subplots(5, 4, figsize=(17, 15), sharex=True, sharey=True); top = max(o['R'] for o in out.values())
for a, k in zip(axs.flat, out):
    cs = sorted(by[k], key=lambda c: c['cl']); e = np.cumsum([R(c) for c in cs]); o = out[k]
    a.plot([datetime.fromtimestamp(c['cl'], UTC) for c in cs], e, color=COL[o['symbol']], lw=1.6); a.axhline(0, color='#999', lw=0.7); a.grid(alpha=0.25)
    a.set_title(o['name'] + (' (not in profile)' if k in EXTRA else ''), fontsize=9.5, color='#a0329a' if k in EXTRA else 'black'); a.text(0.03, 0.95, f"+{o['R']:.0f}R  PF {o['PF']:.2f}\n{o['per_month']}/month  DD {o['ddR']:.0f}R", transform=a.transAxes, va='top', fontsize=8)
for a in list(axs.flat)[len(out):]: a.axis('off')
fig.suptitle('Best Plus 16: cumulative R per EA since 2020 (same scale on every chart; * = not in the profile, for comparison)', fontsize=13); fig.tight_layout(); fig.savefig(H / 'PER_EA_CURVES.png', dpi=105)
print(json.dumps(tot)); [print(f"{o['name']:32s} {'' if o['in_profile'] else 'EXTRA'} {o['symbol']:7s} n {o['trades']:5d} {o['per_month']:5.1f}/m {o['per_day']:.2f}/d R {o['R']:7.1f} PF {o['PF']:.2f} win {o['win']:4.1f} DD {o['ddR']:5.1f} last12m {o['last12m_R']:6.1f} yrs {o['years']}") for o in out.values()]
