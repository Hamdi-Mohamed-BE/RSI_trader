"""Top Stocks System (owner 2026-12-30): data download. Research only. Run from this folder:
  uv run --with yfinance --with pandas --with requests python -I download.py sp500|prices|sec|all
Writes ONLY under data/raw (downloaded files = untrusted data; never executed). Sources (all free, public):
  sp500  : fja05680/sp500 GitHub repo - S&P 500 historical components & changes (point-in-time membership, no survivorship bias)
  prices : Yahoo Finance daily OHLCV + Adj Close (splits / dividends) via yfinance, 2014-01-01 -> today, every ticker that was a member since 2014
  sec    : SEC EDGAR company_tickers.json (ticker -> CIK, exchange) + companyfacts JSON per CIK (shares outstanding history, for point-in-time market caps)"""
import json, sys, time
from pathlib import Path
import requests
H = Path(__file__).resolve().parent; import os
RAW = H / 'data' / 'raw'; RAW.mkdir(parents=True, exist_ok=True); START = os.environ.get('TS_START', '2014-01-01'); PDIR = os.environ.get('TS_PRICES', 'prices')   # 2026-12-30 owner 'from 2000 too': TS_START=1999-01-01 TS_PRICES=prices2000
UA = {'User-Agent': 'CalyxResearch/1.0 research-script'}   # no personal contact data sent (privacy rule); SEC may refuse -> then ask the owner


def sp500():
    r = requests.get('https://api.github.com/repos/fja05680/sp500/contents/', timeout=60); r.raise_for_status()
    files = [f for f in r.json() if f['name'].startswith('S&P 500 Historical Components') and f['name'].endswith('.csv')]
    f = sorted(files, key=lambda f: f['name'])[-1]; b = requests.get(f['download_url'], timeout=120).content
    (RAW / 'sp500_history.csv').write_bytes(b); (RAW / 'sp500_history.source.json').write_text(json.dumps(dict(name=f['name'], url=f['download_url'], sha=f['sha'], bytes=len(b))))
    print('sp500', f['name'], len(b), 'bytes')


def members():
    import csv
    rows = list(csv.DictReader(open(RAW / 'sp500_history.csv', encoding='utf-8')))
    tick = set()
    for r in rows:
        if r['date'] >= START: tick |= {t.strip() for t in r['tickers'].split(',') if t.strip()}
    last = [r for r in rows if r['date'] < START]
    if last: tick |= {t.strip() for t in last[-1]['tickers'].split(',') if t.strip()}   # members on the start date
    return sorted(tick)


def prices():
    import yfinance as yf, pandas as pd
    ticks = members(); ok, bad = [], []
    out = RAW / PDIR; out.mkdir(exist_ok=True)
    for i in range(0, len(ticks), 50):
        part = ticks[i:i + 50]; yt = [t.replace('.', '-') for t in part]
        df = yf.download(yt, start=START, auto_adjust=False, actions=True, group_by='ticker', threads=True, progress=False)
        for t, y in zip(part, yt):
            try: d = df[y].dropna(how='all')
            except KeyError: d = None
            if d is None or d.empty: bad.append(t); continue
            d.to_csv(out / f'{t}.csv'); ok.append(t)
        print('prices', i + len(part), '/', len(ticks), 'ok', len(ok), 'missing', len(bad), flush=True); time.sleep(1)
    (RAW / f'{PDIR}.source.json').write_text(json.dumps(dict(source='Yahoo Finance via yfinance', start=START, ok=len(ok), missing=bad, downloaded=time.strftime('%Y-%m-%d %H:%M'))))


def retry():   # 2026-12-30: tickers missing after the batch run (delisted, renamed or a transient Yahoo error), one by one
    import yfinance as yf
    src = json.loads((RAW / f'{PDIR}.source.json').read_text()); out = RAW / PDIR; still = []
    for t in src['missing']:
        d = yf.download(t.replace('.', '-'), start=START, auto_adjust=False, actions=True, progress=False, multi_level_index=False)
        if d is None or d.empty: still.append(t); continue
        d.to_csv(out / f'{t}.csv'); time.sleep(0.5)
    src.update(missing=still, retried=time.strftime('%Y-%m-%d %H:%M')); (RAW / f'{PDIR}.source.json').write_text(json.dumps(src)); print('retry: still missing', len(still), still)

def sec():
    r = requests.get('https://www.sec.gov/files/company_tickers_exchange.json', headers=UA, timeout=60)
    if r.status_code != 200: sys.exit(f'SEC refused ({r.status_code}): it requires a contact in the User-Agent -> ask the owner')
    (RAW / 'sec_company_tickers_exchange.json').write_bytes(r.content); d = r.json(); idx = {row[2]: (row[0], row[3]) for row in d['data']}
    ticks = members(); out = RAW / 'sec_facts'; out.mkdir(exist_ok=True); miss = []
    for i, t in enumerate(ticks):
        k = idx.get(t.replace('.', '-')) or idx.get(t)
        if not k: miss.append(t); continue
        p = out / f'{t}.json'
        if p.exists(): continue
        x = requests.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(k[0]):010d}.json', headers=UA, timeout=60)
        if x.status_code == 200:
            j = x.json(); keep = {'cik': j.get('cik'), 'entityName': j.get('entityName'), 'exchange': k[1], 'facts': {}}
            for ns, names in (('dei', ('EntityCommonStockSharesOutstanding',)), ('us-gaap', ('CommonStockSharesOutstanding', 'WeightedAverageNumberOfDilutedSharesOutstanding'))):
                for n in names:
                    if n in j.get('facts', {}).get(ns, {}): keep['facts'][f'{ns}:{n}'] = j['facts'][ns][n]['units']
            p.write_text(json.dumps(keep))
        else: miss.append(t)
        time.sleep(0.15)
        if i % 100 == 0: print('sec', i, '/', len(ticks), 'missing', len(miss), flush=True)
    (RAW / 'sec.source.json').write_text(json.dumps(dict(missing=miss, downloaded=time.strftime('%Y-%m-%d %H:%M'))))
    print('sec done, missing', len(miss))


if __name__ == '__main__':
    steps = {'sp500': [sp500], 'prices': [prices], 'retry': [retry], 'sec': [sec], 'all': [sp500, prices, sec]}[sys.argv[1]]
    for f in steps: f()
