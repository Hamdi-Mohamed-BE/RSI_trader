"""Website EA replay (owner 2026-12-30: "re backtest all EAs we have shown in the website with the python backtester and highlight good ideas to revisit").
For every EA on the website: take its OWN native MT5 trades (entry second, side, initial stop / target distance, exit times + partial sizes) and re-run them on
Dukascopy REAL ticks (Research Data / Dukascopy Ticks; USDJPY before 2026-12-05 from CalyxDuka) with the replay core of `MT5 vs Python Ticks 2026-12-21/compare.py`:
entry at the first tick at/after the MT5 entry second (ask buys / bid sells), stop / target at the MT5 distances, stop never filled better than the level,
otherwise exit at the first tick at/after each MT5 exit time. Trailing / moved stops are NOT re-simulated (those exits keep the MT5 exit time).
Source run per EA = the longest on disk: `Best 1-Step Since 2019 2026-12-15/native/<key>` (2019-01 -> 2026-12-14) when the EA is there, else the
website evidence cache 5-year run (source-runs/<slug>/<mode>/5y, ~2021-09 -> 2026-09/11). Window from 2020-01-01 (owner rule).
1R = |MT5 fill - initial stop|; no stop -> 1R = 1% of the entry price (flagged).
NET R (FTMO costs) = Python gross R - FTMO commission (XAU $3, USDJPY $2.5, FX $2.5, indices $0 per lot per side) - MT5 recorded swap - 0.008R slippage
(measured FTMO live 2026-12-26); USD -> R per trade with the MT5 trade's own R-per-USD (gross R / gross USD), median of the EA when gross ~ 0.
No ticks on disk for BTC / ETH / XAG / EURUSD / UK100 (and DE30 only Mon-Tue): those EAs are listed, not replayed.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" [slug ...]"""
import gzip, html, importlib.util, json, re, statistics, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
ROOT = next(p for p in H.parents if p.name == 'AAA EAs').parent; AE = ROOT / 'AAA EAs'; BMR = AE / 'BM Trading Robust Sets 2026-08-04'
def find(name):   # study folders may sit in BMR or BMR/studies (clean-up move)
    for b in (BMR / 'studies', BMR):
        if (b / name).exists(): return b / name
    raise FileNotFoundError(name)
spec = importlib.util.spec_from_file_location('cmp', find('MT5 vs Python Ticks 2026-12-21') / 'compare.py'); C = importlib.util.module_from_spec(spec)
sys.argv, _argv = [sys.argv[0]], sys.argv; spec.loader.exec_module(C); sys.argv = _argv
UTC = timezone.utc; START = int(datetime(2020, 1, 1, tzinfo=UTC).timestamp())
EC = AE / 'EA store/data/evidence-cache/v1'; S19 = find('Best 1-Step Since 2019 2026-12-15') / 'native'
TICK_SYMS = {'XAUUSD', 'USTEC', 'USDJPY'} | {s for s in ('BTCUSD', 'ETHUSD', 'XAGUSD', 'EURUSD', 'UK100') if (C.TICKS / 'CalyxTicks' / s / 'DONE').exists()}   # new symbols once fully downloaded
_day0 = C.day


@C.lru_cache(maxsize=48)
def _day(sym, d):   # scale-aware reader (EURUSD / XAGUSD stored x100000; others x1000); USDJPY before 2026-12-05 from CalyxDuka as before
    if sym == 'USDJPY' and d < C.date(2026, 12, 5): return _day0(sym, d)
    f = C.TICKS / f'CalyxTicks/{sym}/{d}.npz'
    if not f.exists(): return None
    z = np.load(f); sc = float(z['scale'][0]) if 'scale' in z.files else 1000.0
    t = np.concatenate([z['t0'], z['t0'][0] + np.cumsum(z['dt'], dtype=np.int64)]); bi = np.concatenate([z['b0'], z['b0'][0] + np.cumsum(z['db'], dtype=np.int64)])
    return t, bi / sc, (bi + z['s']) / sc
C.day = _day
COMM = {'XAUUSD': 3.0, 'XAGUSD': 3.0, 'USDJPY': 2.5, 'EURUSD': 2.5, 'GBPJPY': 2.5}   # BTC / ETH / UK100: FTMO charges no commission (spread only)
S19_KEY = {'gold-breakout-ql-a': 'gold-breakout-ql'}
STEADY = {'nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'morning-momentum', 'nasdaq-efficiency-breakout', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed',
          'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'gold-breakout-ql-a', 'xau-rsi-vwap'}   # + Donchian / Range Breakout / NQ B2 / BTC GBQL (not website products)
num = lambda x: float(x.replace('\xa0', '').replace(' ', '').strip() or 0)  # noqa: E731
ts = lambda x: int(datetime.strptime(x.strip(), '%Y.%m.%d %H:%M:%S').replace(tzinfo=UTC).timestamp())  # noqa: E731


def tables(f):
    b = gzip.open(f).read() if f.suffix == '.gz' else f.read_bytes(); t = b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8', 'ignore')
    i, j = t.find('>Orders<'), t.find('>Deals<'); assert i > 0 and j > i, f
    cell = lambda r: [html.unescape(re.sub('<[^>]+>', '', c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]  # noqa: E731
    O = {r[1]: r for r in (cell(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[i:j], re.S)) if len(r) == 11 and r[1].isdigit()}
    D = [r for r in (cell(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[j:], re.S)) if len(r) == 13 and r[1].isdigit() and r[4] in ('in', 'out', 'in/out')]
    return O, D


def positions(f):
    O, D = tables(f); open_ = defaultdict(list); out = []
    for r in D:
        t, sym, typ, dr, vol, px, order, com, swap, prof = ts(r[0]), r[2], r[3], r[4], num(r[5]), num(r[6]), r[7], num(r[8]), num(r[9]), num(r[10])
        sym = sym.split('.')[0]
        if dr == 'in':
            sl = num(O[order][6]) if order in O else 0.0; tp = num(O[order][7]) if order in O else 0.0
            p = dict(sym=sym, side=1 if typ == 'buy' else -1, op=t, fill=px, vol=vol, left=vol, sl=sl, tp=tp, cost=com, swap=0.0, gross=0.0, exits=[]); open_[(sym, p['side'])].append(p); out.append(p)
        else:
            side = -1 if typ == 'buy' else 1; q = open_[(sym, side)]; v = vol
            while v > 1e-9 and q:
                p = q[0]; take = min(v, p['left']); p['left'] -= take; p['swap'] += swap * take / vol; p['gross'] += prof * take / vol; p['exits'].append((t, px, take)); v -= take
                if p['left'] <= 1e-9: q.pop(0)
    return [p for p in out if p['exits'] and p['left'] <= 1e-9]


def source(slug):
    k = S19_KEY.get(slug, slug)
    if (S19 / k).exists(): return next((S19 / k).glob('*.htm.gz')), 'native 2019-01 -> 2026-12-14 (Best 1-Step Since 2019)'
    for d in sorted((EC / 'source-runs' / slug).glob('*')):
        for f in (d / '5y.htm', d / '5y.htm.gz'):
            if f.exists():
                m = json.loads((d / '5y.meta.json').read_text(encoding='utf-8')) if (d / '5y.meta.json').exists() else {}; return f, f"website 5y run {m.get('from', '?')} -> {m.get('to', '?')} ({d.name})"
    return None, 'no 5-year native report on disk'


def stats(r):
    r = np.asarray(r); w = r[r > 0].sum(); l = -r[r < 0].sum(); eq = np.cumsum(r); dd = float((np.maximum.accumulate(np.concatenate([[0], eq]))[1:] - eq).max()) if len(r) else 0
    return dict(R=round(float(r.sum()), 1), pf=round(float(w / l), 2) if l else None, win=round(100 * float((r > 0).mean()), 1), dd=round(dd, 1), mean=round(float(r.mean()), 3))


def run(slug, label):
    f, src = source(slug)
    if f is None: return dict(slug=slug, label=label, status=src)
    ps = [p for p in positions(f) if p['op'] >= START]
    if not ps: return dict(slug=slug, label=label, source=src, status='no trades from 2020')
    sym = ps[0]['sym']
    if sym not in TICK_SYMS: return dict(slug=slug, label=label, source=src, symbol=sym, trades=len(ps), status=f'no Dukascopy ticks on disk for {sym}')
    rows = []
    for p in ps:
        rp = C.replay(p)
        if rp and rp['py'] is not None: rows.append((p, rp))
    fac = [rp['mt5'] / p['gross'] for p, rp in rows if abs(p['gross']) > 1]; med = statistics.median(fac) if fac else 0
    gross, net, mt5, years = [], [], [], defaultdict(list)
    for p, rp in rows:
        k = rp['mt5'] / p['gross'] if abs(p['gross']) > 1 else med
        cost_usd = 2 * COMM.get(p['sym'], 0.0) * p['vol'] - p['swap']
        n = rp['py'] - k * cost_usd - 0.008; gross.append(rp['py']); net.append(n); mt5.append(rp['mt5'])
        years[datetime.fromtimestamp(p['op'], UTC).year].append(n)
    t0, t1 = ps[0]['op'], ps[-1]['exits'][-1][0]; months = (t1 - t0) / 86400 / 30.44; days = (t1 - t0) / 86400 * 5 / 7
    nostop = sum(1 for p in ps if not p['sl'])
    out = dict(slug=slug, label=label, in_steady=slug in STEADY, source=src, symbol=sym, trades=len(ps), replayed=len(rows), first=datetime.fromtimestamp(t0, UTC).date().isoformat(),
               last=datetime.fromtimestamp(t1, UTC).date().isoformat(), per_month=round(len(ps) / months, 1), per_day=round(len(ps) / days, 2), no_stop_trades=nostop,
               mt5=stats(mt5), python_gross=stats(gross), python_net=stats(net), years={y: round(sum(v), 1) for y, v in sorted(years.items())},
               positive_years=sum(1 for v in years.values() if sum(v) > 0), n_years=len(years), status='ok')
    nt = np.asarray(net); out['without_best_5_days'] = None
    byday = defaultdict(float)
    for (p, _), n in zip(rows, net): byday[datetime.fromtimestamp(p['op'], UTC).date()] += n
    out['without_best_5_days'] = round(float(nt.sum() - sum(sorted(byday.values())[-5:])), 1)
    return out


def main():
    m = json.loads((EC / 'manifest.json').read_text(encoding='utf-8')); prods = [(e['slug'], e['label']) for e in m['recommended_eas']]
    from importlib import import_module  # noqa: F401
    rl = AE / 'EA store/app/research_products.py'
    extra = re.findall(r"""slug['"]?\s*[:=]\s*['"]([a-z0-9\-]+)['"]""", rl.read_text(encoding='utf-8')) if rl.exists() else []
    have = {s for s, _ in prods}
    for s in dict.fromkeys(extra):
        if s not in have and (EC / 'source-runs' / s).exists(): prods.append((s, s)); have.add(s)
    for s in sorted(p.name for p in (EC / 'products').iterdir()):
        if s not in have: prods.append((s, s)); have.add(s)
    only = set(sys.argv[1:]); P = H / ('RESULTS.json' if not only else 'RESULTS_PARTIAL.json')
    old = {r['slug']: r for r in json.loads(P.read_text(encoding='utf-8'))} if P.exists() and not only else {}   # resume: keep finished EAs, redo the rest
    res = []
    for slug, label in prods:
        if only and slug not in only: continue
        if slug in old and (old[slug].get('status') == 'ok' or not old[slug].get('status', '').startswith('no Dukascopy')): res.append(old[slug]); continue
        r = run(slug, label); res.append(r)
        print(json.dumps({k: r.get(k) for k in ('slug', 'status', 'trades', 'per_month')} | ({'net': r['python_net'], 'mt5': r['mt5']['R']} if r.get('status') == 'ok' else {})), flush=True)
        (H / ('RESULTS.json' if not only else 'RESULTS_PARTIAL.json')).write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
