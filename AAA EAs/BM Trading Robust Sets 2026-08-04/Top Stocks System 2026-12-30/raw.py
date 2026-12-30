"""Top Stocks System raw MAIN (RULES.md). Run from this folder: uv run --with pandas --with numpy --with matplotlib --with yfinance python -I raw.py bench|run"""
import csv, json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; RAW = H / 'data' / 'raw'; START = pd.Timestamp('2015-01-02'); COST = 0.0005; N = int(os.environ.get('TOPN', '3')); SFX = '' if N == 3 else f'_TOP{N}'   # 2026-12-30 owner 'show me top one only': TOPN=1 (same rules)
BACKFILL = os.environ.get('TS_BACKFILL') == '1'   # 2000 study: SEC shares start 2007-09 -> earliest count held constant back to 2000 (ASSUMED, RULES2000.md)
ALIAS_SEC = {'FB': 'META', 'GOOG': 'GOOGL'}; SAME = {'GOOG': 'GOOGL', 'FB': 'META'}   # one line per company


def bench():
    import yfinance as yf
    for t in ('SPY', 'QQQ'):
        d = yf.download(t, start='2014-01-01', auto_adjust=False, actions=True, progress=False, multi_level_index=False); d.to_csv(RAW / f'bench_{t}.csv'); print(t, len(d))


def prices():
    P = {}
    for f in (RAW / os.environ.get('TS_PRICES', 'prices')).glob('*.csv'):   # 2000 study: TS_PRICES=prices2000
        d = pd.read_csv(f, index_col=0, parse_dates=True)
        if len(d) < 20 or 'Close' not in d: continue
        d = d[['Open', 'Close', 'Adj Close', 'Stock Splits']].dropna(subset=['Close']); P[f.stem] = d
    return P


def shares_series(t, P):
    """list of (filed, end, value) for ticker t: all three SEC share fields merged (dei preferred for an end date), original filing per end date, multi-class dei
    summed per filing; values > 5x off the company's own median dropped (filing typos, e.g. YUM / GRMN x1000). 2026-12-30 fix after the first check (see RULES.md)."""
    f = RAW / 'sec_facts' / f'{ALIAS_SEC.get(t, t)}.json'
    if not f.exists(): return []
    d = json.loads(f.read_text()); best = {}
    fo = RAW / 'sec_facts' / f'{ALIAS_SEC.get(t, t)}__old.json'   # 2026-12-30: predecessor CIK (XOM, DIS, ... new holding companies have no older history)
    if fo.exists():
        o = json.loads(fo.read_text())
        for k, v in o['facts'].items(): d['facts'].setdefault(k, {}).setdefault('shares', []); d['facts'][k]['shares'] = d['facts'][k]['shares'] + v.get('shares', [])
    for pri, k in enumerate(('dei:EntityCommonStockSharesOutstanding', 'us-gaap:CommonStockSharesOutstanding', 'us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding')):
        rows = d['facts'].get(k, {}).get('shares', [])
        if k == 'dei:EntityCommonStockSharesOutstanding':
            g = {}
            for r in rows: g.setdefault((r['accn'], r['end']), []).append(r)
            rows = [dict(g_[0], val=sum(x['val'] for x in g_)) for g_ in g.values()]
        for r in sorted(rows, key=lambda r: r['filed']):
            key = r['end']
            if key not in best or pri < best[key][0] or (pri == best[key][0] and r['filed'] < best[key][1]['filed']): best[key] = (pri, r)
    rows = [r for _, r in best.values() if r['val'] > 0]
    sp = P[t]['Stock Splits'] if t in P else None
    if BACKFILL and rows:   # 2026-12-30 fix (AEP 2010-11 x1,000,000 typos in two filings in a row slipped past the local filter): XBRL rows get the global median filter first
        _a = lambda r: r['val'] * (split_after(sp, pd.Timestamp(r['end'])) if sp is not None else 1.0)  # noqa: E731
        _m = float(np.median([_a(r) for r in rows])); rows = [r for r in rows if _m / 5 <= _a(r) <= _m * 5]
    if BACKFILL:   # 2000 mode: SEC cover-page counts (sec_cover.py) before the first XBRL date; as of the filing date; local outlier filter instead of the global median
        cf = RAW / 'sec_cover' / f'{t}.json'; first = min((r['filed'] for r in rows), default='9999')   # 2026-12-30 fix: by FILED date (XBRL comparatives end in 2008 but were filed in 2009 -> MSFT / WMT / JNJ had a 2008-09 -> 2009-10 gap)
        if cf.exists():
            rows += [dict(filed=c['filed'], end=c['filed'], val=c['val'], accn=c['acc']) for c in json.loads(cf.read_text()) if c['val'] and c['filed'] < first]
        rows = sorted((r for r in rows if r['val'] > 0), key=lambda r: r['end'])
        if not rows: return []
        adj = [r['val'] * (split_after(sp, pd.Timestamp(r['end'])) if sp is not None else 1.0) for r in rows]
        keep = [r for i, r in enumerate(rows) if not (all(not (adj[j] / 3 <= adj[i] <= adj[j] * 3) for j in (i - 1, i + 1) if 0 <= j < len(rows)) and len(rows) > 2)]
        return sorted(((pd.Timestamp(r['filed']), pd.Timestamp(r['end']), float(r['val'])) for r in keep), key=lambda x: x[0])
    if not rows: return []
    adj = lambda r: r['val'] * (split_after(sp, pd.Timestamp(r['end'])) if sp is not None else 1.0)  # noqa: E731  in today's split units (the typo filter must ignore real splits)
    med = float(np.median([adj(r) for r in rows])); rows = [r for r in rows if med / 5 <= adj(r) <= med * 5]
    return sorted(((pd.Timestamp(r['filed']), pd.Timestamp(r['end']), float(r['val'])) for r in rows), key=lambda x: x[0])


def split_after(sp, day):   # cumulative split factor strictly after `day` up to today (yfinance Close is split-adjusted to today)
    s = sp[sp.index > day]; s = s[s > 0]; return float(np.prod(s.values)) if len(s) else 1.0


def mcap(t, day, P, SH):
    d = P.get(t)
    if d is None: return None
    c = d['Close'][d.index <= day]
    if c.empty or (day - c.index[-1]).days > 7: return None
    if t == 'BRK.B':
        frac = min(max((day.year + day.day_of_year / 366 - 2015) / 11, 0), 1); return float(c.iloc[-1]) * (2.46e9 + (2.16e9 - 2.46e9) * frac)
    allr = SH.get(t, []); rows = [r for r in allr if r[0] <= day]
    if not rows and allr and (t in ('GOOGL',) or BACKFILL): rows = allr[:1]   # Alphabet files from 2016-02 (Google Inc before): first count back-filled (RULES.md)
    if not rows: return None
    filed, end, val = rows[-1]
    if (day - end).days > 400 and not ((t == 'GOOGL' or BACKFILL) and day < end): return None
    return float(c.iloc[-1]) * val * split_after(d['Stock Splits'], end)   # raw price = c x S(day), raw shares = val x S(end) / S(day) -> mcap = c x val x S(end). First run divided by S(day) (bug, kept in bugged-first-run/)


def membership():
    rows = [(pd.Timestamp(r['date']), {x.strip() for x in r['tickers'].split(',') if x.strip()}) for r in csv.DictReader(open(RAW / 'sp500_history.csv', encoding='utf-8'))]
    return sorted(rows, key=lambda x: x[0])


def run():
    P = prices(); SH = {t: shares_series(t, P) for t in P}; MEM = membership()
    ex = {row[2]: row[3] for row in json.loads((RAW / 'sec_company_tickers_exchange.json').read_text())['data']}
    days = P['AAPL'].index[P['AAPL'].index >= START - pd.Timedelta(days=10)]
    month_end = [d for i, d in enumerate(days[:-1]) if days[i + 1].month != d.month]
    def top(day, nasdaq):
        mem = [m for dd, m in MEM if dd <= day][-1]; caps = {}
        for t in mem:
            t2 = SAME.get(t, t)
            if nasdaq and ex.get(ALIAS_SEC.get(t2, t2).replace('.', '-')) != 'Nasdaq': continue
            m = mcap(t2, day, P, SH)
            if m: caps[t2] = max(caps.get(t2, 0), m)
        return sorted(caps, key=caps.get, reverse=True), caps
    out = {}
    for uni, nas in (('SP500', False), ('US100', True)):
        sched = {}
        for d in month_end:
            nxt = days[days > d]
            if len(nxt) and nxt[0] >= START: rk, caps = top(d, nas); sched[nxt[0]] = (rk[:N], {k: round(caps[k] / 1e9) for k in rk[:6]})
        first = min(sched); hold = {}; cash = 0.0; trades = []; eq = []; log = []
        tr = lambda t, day: P[t]['Adj Close'] / P[t]['Close']  # noqa: E731
        for day in days[days >= first]:
            if day in sched:
                want, caps = sched[day]; log.append(dict(date=str(day.date()), top=want, caps_bn=caps))
                px = {t: float(P[t].loc[:day, 'Open'].iloc[-1] * tr(t, day).loc[:day].iloc[-1]) for t in set(want) | set(hold)}
                if not hold: hold = {t: 300.0 / N * (1 - COST) / px[t] for t in want}; trades += [(str(day.date()), 'buy', t) for t in want]
                else:
                    sell = [t for t in hold if t not in want]; buy = [t for t in want if t not in hold]
                    for t in sell: cash += hold.pop(t) * px[t] * (1 - COST); trades.append((str(day.date()), 'sell', t))
                    for t in buy: hold[t] = cash / len(buy) * (1 - COST) / px[t]; trades.append((str(day.date()), 'buy', t))
                    if buy: cash = 0.0
            v = cash + sum(q * float(P[t]['Adj Close'].loc[:day].iloc[-1]) for t, q in hold.items()); eq.append((day, v))
        e = pd.Series([v for _, v in eq], index=[d for d, _ in eq]); out[uni] = dict(equity=e, trades=trades, log=log)
    for t in ('SPY', 'QQQ'):
        b = pd.read_csv(RAW / f'bench_{t}.csv', index_col=0, parse_dates=True)['Adj Close']; b = b[b.index >= out['SP500']['equity'].index[0]]; out[t] = dict(equity=300 * b / b.iloc[0], trades=[], log=[])
    res = {}
    for k, o in out.items():
        e = o['equity']; r = e.pct_change().dropna(); yrs = (e.index[-1] - e.index[0]).days / 365.25; mo = yrs * 12
        res[k] = dict(start=str(e.index[0].date()), end=str(e.index[-1].date()), start_usd=300, end_usd=round(float(e.iloc[-1]), 2), total_pct=round(100 * (e.iloc[-1] / e.iloc[0] - 1), 1),
                      cagr_pct=round(100 * ((e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1), 2), max_dd_pct=round(100 * float((1 - e / e.cummax()).max()), 1),
                      sharpe=round(float(r.mean() / r.std() * np.sqrt(252)), 2), trades=len(o['trades']), trades_per_month=round(len(o['trades']) / mo, 2), trades_per_day=round(len(o['trades']) / (yrs * 252), 3),
                      years={str(y): round(100 * (float(e[e.index.year == y].iloc[-1]) / float(e[e.index < pd.Timestamp(f'{y}-01-01')].iloc[-1] if (e.index < pd.Timestamp(f'{y}-01-01')).any() else e.iloc[0]) - 1), 1) for y in sorted(set(e.index.year))},
                      changes=o['trades'])
        if o['log']: res[k]['holdings_by_year'] = {l['date'][:4]: l['top'] for l in o['log'] if l['date'][5:7] == '01'}
    (H / f'RESULTS_RAW{SFX}.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items(): print(k, {x: v[x] for x in ('end_usd', 'total_pct', 'cagr_pct', 'max_dd_pct', 'sharpe', 'trades', 'trades_per_month', 'trades_per_day')}, '\n   years', v['years'], '\n   jan holdings', v.get('holdings_by_year'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=140)
    for k, c in (('SP500', '#2a6fdb'), ('US100', '#d4a017'), ('SPY', '#888888'), ('QQQ', '#555555')):
        e = out[k]['equity']; ax.plot(e.index, 100 * (e / e.iloc[0] - 1), color=c, lw=2 if k in ('SP500', 'US100') else 1.2, ls='-' if k in ('SP500', 'US100') else '--',
                                       label=f"{k if k in ('SPY', 'QQQ') else f'Top {N} ' + k}: {res[k]['total_pct']:+.0f}% (CAGR {res[k]['cagr_pct']}%, max DD {res[k]['max_dd_pct']}%)")
    ax.axhline(0, color='#aaa', lw=0.6); ax.set_ylabel('Return % (dividends reinvested)'); ax.legend(frameon=False, loc='upper left')
    ax.set_title(f'Top Stocks raw: top {N} by market cap, monthly update, buy and hold, $300 start, 2015 -> latest')
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    fig.tight_layout(); fig.savefig(H / f'BALANCE_RAW{SFX}.png')


if __name__ == '__main__': {'bench': bench, 'run': run}[sys.argv[1]]()
