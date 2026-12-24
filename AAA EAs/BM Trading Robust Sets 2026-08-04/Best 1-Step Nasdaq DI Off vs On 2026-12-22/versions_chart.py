"""2026-12-22 owner: "show me all versions graphs for the Nasdaq 5M EA we have, the ATR stops and old 0.6% stop etc".
Existing native ledgers only (no new runs except this folder's dion / dioff):
 A) Nasdaq 5M Carry Fix 2026-11-09 (Model 4, $10k, 1%, 2019-07-16 -> 2026-11-10): held-trade rule x stop x DI.
 B) Nasdaq 5M Wide Stop Pipeline 2026-11-02 (Model 1, $10k, 1%, 2019 -> 2026-11-01, skip-the-day era, ATR6 trail from +1R, no TP): stop width x DI.
 C) this folder native/dion, dioff (installed EA, Model 4, $100k, 0.5%, to 2026-12-14).
R = net / (risk % x balance before the trade). Curves start at 2020-01-01 (owner rule). Cumulative R."""
import gzip, json
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; B = H.parent; CF = B / 'Nasdaq 5M Carry Fix 2026-11-09/native'; WS = B / 'Nasdaq 5M Wide Stop Pipeline 2026-11-02/native'
T0 = '2020-01-01'


def led(f, risk=0.01, dep=10000.0):
    t = json.load(gzip.open(f)); bal = dep; out = []
    for x in sorted(t, key=lambda x: x['close_time']):
        r = x['net_profit'] / (risk * bal); bal += x['net_profit']
        if x['open_time'] >= T0: out.append((x['close_time'], r))
    return out


def stats(rows):
    r = [v for _, v in rows]; w = sum(v for v in r if v > 0); l = -sum(v for v in r if v < 0); eq = pk = dd = 0
    for v in r: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    y0 = datetime.fromisoformat(rows[0][0]); y1 = datetime.fromisoformat(rows[-1][0]); mo = (y1 - y0).days / 30.4375
    return dict(trades=len(r), per_month=round(len(r) / mo, 1), per_day=round(len(r) / ((y1 - y0).days * 252 / 365.25), 2), win=round(100 * sum(v > 0 for v in r) / len(r), 1),
                r=round(sum(r), 1), pf=round(w / l, 2), dd=round(dd, 1))


def panel(ax, series, title):
    for lab, rows, kw in series:
        xs = [datetime.fromisoformat(a) for a, _ in rows]; ys = []; c = 0
        for _, v in rows: c += v; ys.append(c)
        s = stats(rows); ax.plot(xs, ys, label=f"{lab}: {s['r']:+.0f}R, PF {s['pf']}, DD {s['dd']}R, {s['trades']} tr", **kw)
    ax.set_title(title, fontsize=11); ax.axhline(0, color='#999', lw=0.8); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc='upper left'); ax.set_ylabel('cumulative R')


OUT = {}
def S(lab, f, risk=0.01, dep=10000.0, **kw):
    rows = led(f, risk, dep); OUT[lab] = stats(rows); return (lab, rows, kw)


# A) carry rule x stop, DI OFF / DI ON
fig, axs = plt.subplots(2, 1, figsize=(13, 11), sharex=True)
A_OFF = [S('ATR6 + REPLACE (installed rule)', CF / 'nw-USTEC-REPLACE-all/trades.json.gz', color='#1f4e9c', lw=2.4),
         S('ATR6 + skip the day (pre-Nov 9)', CF / 'nw-USTEC-PROD-all/trades.json.gz', color='#6a9bd8', lw=1.6),
         S('ATR6 + flip only', CF / 'nw-USTEC-FLIP_ONLY-all/trades.json.gz', color='#2e9e6b', lw=1.4),
         S('ATR6 + late entry', CF / 'nw-USTEC-LATE-all/trades.json.gz', color='#9a6bc4', lw=1.4),
         S('OLD 0.60% stop + skip the day (Sep-Nov build)', CF / 'nw-USTEC-PCT_PROD-all/trades.json.gz', color='#d1495b', lw=2.0),
         S('OLD 0.60% stop + REPLACE', CF / 'nw-USTEC-PCT_REPLACE-all/trades.json.gz', color='#e8875b', lw=1.4),
         S('OLD 0.60% stop + flip only', CF / 'nw-USTEC-PCT_FLIP_ONLY-all/trades.json.gz', color='#c9a227', lw=1.4)]
A_ON = [S('DI ON  ATR6 + REPLACE (installed default)', CF / 'nw-USTEC-REPLACE_DION-all/trades.json.gz', color='#1f4e9c', lw=2.4),
        S('DI ON  ATR6 + skip the day', CF / 'nw-USTEC-PROD_DION-all/trades.json.gz', color='#6a9bd8', lw=1.6),
        S('DI ON  ATR6 + flip only', CF / 'nw-USTEC-FLIP_ONLY_DION-all/trades.json.gz', color='#2e9e6b', lw=1.4),
        S('DI ON  ATR6 + late entry', CF / 'nw-USTEC-LATE_DION-all/trades.json.gz', color='#9a6bc4', lw=1.4)]
panel(axs[0], A_OFF, 'Nasdaq 5M, DI OFF: stop type x held-trade rule (native Model 4, 1% per trade, Jan 2020 - Nov 2026)')
panel(axs[1], A_ON, 'Nasdaq 5M, DI ON: held-trade rule (no 0.60% DI ON runs in this study)')
fig.tight_layout(); fig.savefig(H / 'N5_VERSIONS_STOP_RULE.png', dpi=110); plt.close(fig)

# B) stop width (Model 1, skip-the-day era)
cols = {'P040': '#f4a259', 'P060': '#d1495b', 'P080': '#b56576', 'P100': '#8d5a97', 'P115': '#6d6875', 'P130': '#5b8e7d', 'P150': '#3d7a5b', 'P200': '#264653',
        'A6': '#1f4e9c', 'A9': '#4c8bd6', 'A12': '#8fb8ea'}
fig, axs = plt.subplots(2, 1, figsize=(13, 11), sharex=True)
for ax, di in zip(axs, ('DION', 'DIOFF')):
    ser = []
    for k, c in cols.items():
        f = WS / f'nw-USTEC-{k}_M1_{di}-full/trades.json.gz'
        if f.exists():
            lab = (f'ATR {k[1:]}x stop' if k[0] == 'A' else f'{int(k[1:]) / 100:.2f}% stop') + (' (installed)' if k == 'A6' else ' (old)' if k == 'P060' else '')
            ser.append(S(f'{di} {lab}', f, color=c, lw=2.4 if k in ('A6', 'P060') else 1.2))
    panel(ax, ser, f"Nasdaq 5M stop width, DI {'ON' if di == 'DION' else 'OFF'} (native Model 1, skip-the-day rule, ATR6 trail from +1R, no TP, 1%, Jan 2020 - Nov 2026)")
fig.tight_layout(); fig.savefig(H / 'N5_VERSIONS_STOP_WIDTH.png', dpi=110); plt.close(fig)

# C) installed EA, DI ON vs OFF (this folder)
c = [(lab, H / f'native/{k}/trades.json.gz', col) for lab, k, col in (('DI ON (installed default)', 'dion', '#1f4e9c'), ('DI OFF', 'dioff', '#d1495b'))]
if all(f.exists() for _, f, _ in c):
    fig, ax = plt.subplots(figsize=(13, 6)); panel(ax, [S('NOW ' + lab, f, 0.005, 100000.0, color=col, lw=2.2) for lab, f, col in c], 'Installed Nasdaq 5M EA (ATR6 + REPLACE), DI ON vs OFF (native Model 4, Jan 2020 - 14 Dec 2026)')
    fig.tight_layout(); fig.savefig(H / 'N5_NOW_DI.png', dpi=110); plt.close(fig)
(H / 'VERSIONS.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
for k, v in OUT.items(): print(f'{k:52s}', v)
