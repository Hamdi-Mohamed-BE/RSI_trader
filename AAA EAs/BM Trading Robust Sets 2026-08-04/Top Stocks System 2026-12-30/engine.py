"""Fast daily engine for the Top Stocks System (stage 5 + update-speed graph). Same data and rules as raw.py, vectorised:
point-in-time market cap per day (split-adjusted close x SEC shares as of the filing date x splits after the report date; raw.py share cleaning reused),
S&P 500 membership per day, Nasdaq flag (SEC exchange). Total-return prices (dividends reinvested), cost 0.05% per buy / sell.
simulate(cfg, start, end) -> equity Series, trades list. cfg keys:
  uni 'SP500'|'US100'   N 1-5   upd 'W'|'M'|'Q'|'Y' (decide on the period's last close, trade next open)
  rank 'mcap' | 'mom63' | 'mom126' | 'mom252' (momentum = total return over that many days among the 20 largest)
  exit 'hold' | ('atr', k) static k x ATR14 below entry | ('chand', k) k x ATR14 below the highest close since entry | ('trail', p) p below the highest close |
       ('sma', n) close below SMA n -> out next open      filt 'none' | 'spy200' (SPY close < SMA200 at the update -> hold cash) | 'stock200' (skip names below their SMA200)
A stopped name is re-bought only at a later update if it is still selected. Names that stay are not trimmed; new buys share the free cash equally."""
import csv, importlib.util, json, os
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; RAW = H / 'data' / 'raw'; COST = 0.0005
s = importlib.util.spec_from_file_location('raw', H / 'raw.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
D = None


def load():
    global D
    if D is not None: return D
    import os; FROM = os.environ.get('TS_FROM', '2014-01-02'); cache = H / 'data' / ('engine_cache.npz' if FROM == '2014-01-02' else f'engine_cache_{FROM[:4]}.npz')
    P = R.prices(); SAME = R.SAME
    ticks = sorted(t for t in P if t not in SAME)
    days = P['AAPL'].index[P['AAPL'].index >= pd.Timestamp(FROM)]
    if cache.exists():
        z = np.load(cache, allow_pickle=True); D = {k: z[k] for k in z.files}; D['days'] = pd.DatetimeIndex(D['days']); D['ticks'] = list(D['ticks']); return D
    n, m = len(days), len(ticks); O = np.full((n, m), np.nan); C = O.copy(); Hh = O.copy(); Ll = O.copy(); MC = O.copy(); MEM = np.zeros((n, m), bool)
    for j, t in enumerate(ticks):
        d = P[t].reindex(days); f = d['Adj Close'] / d['Close']
        raw = pd.read_csv(RAW / os.environ.get('TS_PRICES', 'prices') / f'{t}.csv', index_col=0, parse_dates=True).reindex(days)
        C[:, j] = d['Adj Close']; O[:, j] = d['Open'] * f; Hh[:, j] = raw['High'] * f; Ll[:, j] = raw['Low'] * f
        sh = R.shares_series(t, P); sp = P[t]['Stock Splits']
        if t == 'BRK.B':
            fr = np.clip((days.year + days.day_of_year / 366 - 2015) / 11, 0, 1); MC[:, j] = d['Close'].values * (2.46e9 + (2.16e9 - 2.46e9) * fr); continue
        if not sh: continue
        filed = np.array([x[0] for x in sh], 'datetime64[ns]'); idx = np.searchsorted(filed, days.values, 'right') - 1
        val = np.array([x[2] * R.split_after(sp, x[1]) for x in sh]); end = np.array([x[1] for x in sh], 'datetime64[ns]')
        if t == 'GOOGL' or R.BACKFILL: idx = np.where(idx < 0, 0, idx)
        ok = idx >= 0; v = np.where(ok, val[np.maximum(idx, 0)], np.nan)
        age = (days.values - end[np.maximum(idx, 0)]).astype('timedelta64[D]').astype(float); v = np.where((age > 400) & (t != 'GOOGL') & ~(R.BACKFILL & (age < 0)), np.nan, v)
        MC[:, j] = d['Close'].values * v
    mem = R.membership(); k = 0
    for i, day in enumerate(days):
        while k + 1 < len(mem) and mem[k + 1][0] <= day: k += 1
        s_ = {SAME.get(x, x) for x in mem[k][1]}
        for j, t in enumerate(ticks): MEM[i, j] = t in s_
    ex = {row[2]: row[3] for row in json.loads((RAW / 'sec_company_tickers_exchange.json').read_text())['data']}
    NAS = np.array([ex.get(R.ALIAS_SEC.get(t, t).replace('.', '-')) == 'Nasdaq' for t in ticks])
    BF = 'bench_' if FROM == '2014-01-02' else 'bench2000_'
    spy = pd.read_csv(RAW / f'{BF}SPY.csv', index_col=0, parse_dates=True)['Adj Close'].reindex(days).ffill().values
    qqq = pd.read_csv(RAW / f'{BF}QQQ.csv', index_col=0, parse_dates=True)['Adj Close'].reindex(days).ffill().values
    D = dict(days=days, ticks=ticks, O=O, C=C, H=Hh, L=Ll, MC=MC, MEM=MEM, NAS=NAS, SPY=spy, QQQ=qqq)
    np.savez_compressed(cache, **{k: (np.array(v, dtype=object) if k == 'ticks' else (v.values if k == 'days' else v)) for k, v in D.items()}); return D


def indicators(D):
    if 'ATR' in D: return
    C, Hh, L = D['C'], D['H'], D['L']; pc = np.vstack([np.full((1, C.shape[1]), np.nan), C[:-1]])
    tr = np.nanmax(np.stack([Hh - L, np.abs(Hh - pc), np.abs(L - pc)]), 0)
    D['ATR'] = pd.DataFrame(tr).rolling(14, min_periods=14).mean().values
    for n in (50, 100, 200): D[f'SMA{n}'] = pd.DataFrame(C).rolling(n, min_periods=n).mean().values
    D['SPY200'] = pd.Series(D['SPY']).rolling(200).mean().values


def update_days(days, upd):
    key = {'W': lambda d: (d.isocalendar().year, d.isocalendar().week), 'M': lambda d: (d.year, d.month), 'Q': lambda d: (d.year, (d.month - 1) // 3), 'Y': lambda d: d.year}[upd]
    k = [key(d) for d in days]; return [i for i in range(len(days) - 1) if k[i + 1] != k[i]]   # last trading day of each period


def select(D, i, cfg):
    mc = D['MC'][i].copy(); ok = D['MEM'][i] & np.isfinite(mc) & np.isfinite(D['C'][i])
    if cfg['uni'] == 'US100': ok &= D['NAS']
    mc[~ok] = -1; order = np.argsort(-mc); order = [j for j in order if mc[j] > 0]
    if cfg['rank'] != 'mcap':
        L = int(cfg['rank'][3:]); pool = order[:20]
        mom = {j: D['C'][i, j] / D['C'][i - L, j] - 1 for j in pool if i - L >= 0 and np.isfinite(D['C'][i - L, j])}
        order = sorted(mom, key=mom.get, reverse=True)
    if cfg.get('filt') == 'stock200': order = [j for j in order if np.isfinite(D['SMA200'][i, j]) and D['C'][i, j] >= D['SMA200'][i, j]]
    if cfg.get('filt') == 'spy200' and np.isfinite(D['SPY200'][i]) and D['SPY'][i] < D['SPY200'][i]: return []
    return order[:cfg['N']]


def simulate(cfg, start, end, cap=300.0):
    D = load(); indicators(D); days = D['days']; O, C, L = D['O'], D['C'], D['L']
    a = int(np.searchsorted(days, pd.Timestamp(start))); b = int(np.searchsorted(days, pd.Timestamp(end)))
    ups = set(update_days(days, cfg['upd'])); ex = cfg['exit']; cash = cap; pos = {}; eq = np.full(b - a, np.nan); trades = []; pending = None
    first = True
    for i in range(a, b):
        if first or pending is not None:   # trade at today's open (decision on the previous close; the first day buys at once)
            want = pending if pending is not None else select(D, i - 1, cfg); first = False; pending = None
            for j in [j for j in pos if j not in want]:
                px = O[i, j] if np.isfinite(O[i, j]) else C[i - 1, j]; cash += pos.pop(j)['q'] * px * (1 - COST); trades.append((i, 'sell', j))
            buys = [j for j in want if j not in pos and np.isfinite(O[i, j])]
            for j in buys:
                amt = cash / len(buys); px = O[i, j]; pos[j] = dict(q=amt * (1 - COST) / px, e=px, hi=px, atr=D['ATR'][i - 1, j]); trades.append((i, 'buy', j))
            if buys: cash = 0.0
        if ex != 'hold':   # stops during the day
            for j in list(pos):
                p = pos[j]; kind, k = ex
                if kind == 'sma':
                    if np.isfinite(D[f'SMA{k}'][i - 1, j]) and C[i - 1, j] < D[f'SMA{k}'][i - 1, j]:
                        px = O[i, j]; cash += p['q'] * px * (1 - COST); pos.pop(j); trades.append((i, 'stop', j))
                    continue
                if kind == 'atr': st = p['e'] - k * p['atr']
                elif kind == 'chand': st = p['hi'] - k * D['ATR'][i - 1, j]
                else: st = p['hi'] * (1 - k)
                if np.isfinite(st) and np.isfinite(L[i, j]) and L[i, j] <= st:
                    px = min(O[i, j], st) if np.isfinite(O[i, j]) else st; cash += p['q'] * px * (1 - COST); pos.pop(j); trades.append((i, 'stop', j))
        for j in pos:
            if np.isfinite(C[i, j]): pos[j]['hi'] = max(pos[j]['hi'], C[i, j])
        eq[i - a] = cash + sum(p['q'] * (C[i, j] if np.isfinite(C[i, j]) else p['e']) for j, p in pos.items())
        if i in ups and i + 1 < b: pending = select(D, i, cfg)
    return pd.Series(eq, index=days[a:b]), trades


def stats(e, trades):
    e = e.dropna(); r = e.pct_change().dropna(); yrs = max((e.index[-1] - e.index[0]).days / 365.25, 1e-9); dd = float((1 - e / e.cummax()).max())
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    return dict(total_pct=round(100 * (e.iloc[-1] / e.iloc[0] - 1), 1), cagr_pct=round(100 * cagr, 2), max_dd_pct=round(100 * dd, 1), mar=round(cagr / dd, 3) if dd > 0 else 0,
                sharpe=round(float(r.mean() / r.std() * np.sqrt(252)), 2) if r.std() > 0 else 0, trades=len(trades), trades_per_month=round(len(trades) / (yrs * 12), 2),
                trades_per_day=round(len(trades) / (yrs * 252), 3), end_usd=round(float(e.iloc[-1]), 2))
