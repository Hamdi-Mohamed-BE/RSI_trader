r"""Owner 2026-12-21 approved ("try it then"): Dukascopy XAUUSD real ticks (bid/ask, UTC ms; dukascopy-node 1.52.0) for the 18:00-19:00 New York hour of every
trading evening (Sunday to Thursday), 2016-01-03 -> 2026-12-17. Dukascopy spot gold has the same daily break as the futures (checked: last tick ~16:59:59 NY,
first tick 18:00:00 NY on 2016 / 2020 / 2024 / 2026 samples). Kept: ticks where bid or ask changed, bid > 0, ask >= bid.
Storage: MT5 Common\Files\CalyxDukaXAUReopen\<YYYYMMDD>.npz (t int64 ms, b/a float64); data/MANIFEST.json (ticks, first, median spread, sha256). python download.py [workers]"""
import hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; NODE = H.parent / 'USDJPY Gotobi PLB Raw 2026-12-08/tools/node_modules/dukascopy-node/dist/cli/index.js'
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxDukaXAUReopen'; OUT.mkdir(parents=True, exist_ok=True); TMP = H / 'tmp'; TMP.mkdir(exist_ok=True)


def nth_sunday(y, m, n):
    d = date(y, m, 1); return d + timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))


def ny_offset(d):   # US DST: 2nd Sunday of March -> 1st Sunday of November (evenings after the change)
    return -4 if nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1) else -5


def windows(a=date(2016, 1, 3), b=date(2026, 12, 17)):
    out, d = [], a
    while d <= b:
        if d.weekday() in (6, 0, 1, 2, 3):   # Sunday .. Thursday evenings
            s = datetime(d.year, d.month, d.day, 18, tzinfo=timezone.utc) - timedelta(hours=ny_offset(d))
            out.append(dict(id=d.strftime('%Y%m%d'), ny_date=d.isoformat(), start_utc=s.isoformat()))
        d += timedelta(days=1)
    return out


def fetch(w):
    f = OUT / f"{w['id']}.npz"
    if f.exists(): return w['id'], 'cached'
    a = datetime.fromisoformat(w['start_utc']); b = a + timedelta(hours=1); d = TMP / w['id']; d.mkdir(exist_ok=True)
    for attempt in range(4):
        for old in d.glob('*.csv'): old.unlink()
        r = subprocess.run(['node', str(NODE), '-i', 'xauusd', '-from', a.strftime('%Y-%m-%dT%H:%M:%S.000Z'), '-to', b.strftime('%Y-%m-%dT%H:%M:%S.000Z'), '-t', 'tick', '-f', 'csv',
                            '-dir', str(d), '-bs', '10', '-bp', '300', '-r', '5', '-rp', '2000'], capture_output=True, text=True)
        csv = list(d.glob('*.csv'))
        if r.returncode == 0 and csv: break
    else: return w['id'], 'FAILED ' + (r.stdout[-200:] + r.stderr[-200:]).replace('\n', ' ')
    if csv[0].stat().st_size == 0: shutil.rmtree(d, ignore_errors=True); np.savez_compressed(f, t=np.zeros(0, np.int64), b=np.zeros(0), a=np.zeros(0)); return w['id'], 0
    df = pd.read_csv(csv[0], usecols=['timestamp', 'askPrice', 'bidPrice'])
    tt = df.timestamp.to_numpy(np.int64); ask = df.askPrice.to_numpy(np.float64); bid = df.bidPrice.to_numpy(np.float64)
    o = np.argsort(tt, kind='stable'); tt, ask, bid = tt[o], ask[o], bid[o]
    keep = np.ones(len(tt), bool); keep[1:] = (bid[1:] != bid[:-1]) | (ask[1:] != ask[:-1]); keep &= (bid > 0) & (ask >= bid)
    np.savez_compressed(f, t=tt[keep], b=bid[keep], a=ask[keep]); shutil.rmtree(d, ignore_errors=True)
    return w['id'], int(keep.sum())


def main():
    ws = windows(); (H / 'data/windows.json').write_text(json.dumps(ws, indent=1), encoding='utf-8')
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for i, (k, n) in enumerate(ex.map(fetch, ws)): print(i + 1, len(ws), k, n, flush=True)
    man = {}
    for w in ws:
        f = OUT / f"{w['id']}.npz"
        if not f.exists(): man[w['id']] = dict(missing=True); continue
        z = np.load(f); t = z['t']
        man[w['id']] = dict(ticks=int(len(t)), first=int(t[0]) if len(t) else None, median_spread=float(np.median(z['a'] - z['b'])) if len(t) else None,
                            bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    (H / 'data/MANIFEST.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    tot = sum(v.get('bytes', 0) for v in man.values()); print('DONE windows', len(ws), 'missing', sum(1 for v in man.values() if v.get('missing')),
                                                              'empty', sum(1 for v in man.values() if v.get('ticks') == 0), 'MB', round(tot / 1e6, 1), flush=True)


if __name__ == '__main__':
    main()
