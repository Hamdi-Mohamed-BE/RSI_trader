r"""Owner 2026-12-09 approved: Dukascopy XAUUSD real ticks (bid/ask, UTC ms; dukascopy-node 1.52.0) for the hours around each NFP / CPI / FOMC release.
Window per release: release -2 h .. +3 h (whole hours). CONTROL windows (same weekday and clock time on a non-event day, 7 days earlier, else 7 days later,
else 14 days earlier) are downloaded the same way for the random-day control. Kept: ticks where bid or ask changed, bid > 0, ask >= bid.
Storage: MT5 Common\Files\CalyxDukaXAU\<id>.npz (t int64 ms, b/a float64); MANIFEST.json (ticks, first/last, median spread, sha256). python download.py [workers]"""
import hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; NODE = H.parent / 'USDJPY Gotobi PLB Raw 2026-12-08/tools/node_modules/dukascopy-node/dist/cli/index.js'
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxDukaXAU'; OUT.mkdir(parents=True, exist_ok=True); TMP = H / 'tmp'; TMP.mkdir(exist_ok=True)


def windows():
    ev = json.loads((H / 'calendar.json').read_text(encoding='utf-8'))['events']
    days = {datetime.fromisoformat(e['release_utc']).date() for e in ev}
    busy = days | {d + timedelta(days=k) for d in days for k in (-1, 1)}
    out = []
    for e in ev:
        t = datetime.fromisoformat(e['release_utc']); tag = f"{e['kind']}_{t:%Y%m%d}"
        out.append(dict(id=tag, kind=e['kind'], role='event', release_utc=e['release_utc']))
        cands = [(t + timedelta(days=k)).isoformat() for k in (-7, 7, -14, 14, -21, 21) if (t + timedelta(days=k)).date() not in busy]
        out.append(dict(id=f'CTRL_{tag}', kind=e['kind'], role='control', release_utc=cands[0], candidates=cands, event=tag))
    return out


def fetch(w):
    if w['role'] == 'control':   # first candidate day with real trading (>= 5,000 ticks); holidays / empty days skipped
        f = OUT / f"{w['id']}.npz"
        if f.exists(): return w['id'], 'cached'
        for c in w['candidates']:
            k, n = fetch1(dict(w, release_utc=c, id=w['id'] + '_try'))
            g = OUT / f"{w['id']}_try.npz"
            if isinstance(n, int) and n >= 5000: g.replace(f); w['release_utc'] = c; return w['id'], n
            if g.exists(): g.unlink()
        return w['id'], 'FAILED no control day'
    return fetch1(w)


def fetch1(w):
    f = OUT / f"{w['id']}.npz"
    if f.exists(): return w['id'], 'cached'
    t = datetime.fromisoformat(w['release_utc']); a = (t - timedelta(hours=2)).replace(minute=0, second=0); b = (t + timedelta(hours=3)).replace(minute=0, second=0) + timedelta(hours=1 if t.minute else 0)
    d = TMP / w['id']; d.mkdir(exist_ok=True)
    for attempt in range(4):
        for old in d.glob('*.csv'): old.unlink()
        r = subprocess.run(['node', str(NODE), '-i', 'xauusd', '-from', a.strftime('%Y-%m-%dT%H:%M:%S.000Z'), '-to', b.strftime('%Y-%m-%dT%H:%M:%S.000Z'), '-t', 'tick', '-f', 'csv',
                            '-dir', str(d), '-bs', '10', '-bp', '300', '-r', '5', '-rp', '2000'], capture_output=True, text=True)
        csv = list(d.glob('*.csv'))
        if r.returncode == 0 and csv: break
    else: return w['id'], 'FAILED ' + (r.stdout[-200:] + r.stderr[-200:]).replace('\n', ' ')
    if csv[0].stat().st_size == 0: csv[0].unlink(); d.rmdir(); np.savez_compressed(f, t=np.zeros(0, np.int64), b=np.zeros(0), a=np.zeros(0)); return w['id'], 0
    df = pd.read_csv(csv[0], usecols=['timestamp', 'askPrice', 'bidPrice'])
    tt = df.timestamp.to_numpy(np.int64); ask = df.askPrice.to_numpy(np.float64); bid = df.bidPrice.to_numpy(np.float64)
    o = np.argsort(tt, kind='stable'); tt, ask, bid = tt[o], ask[o], bid[o]
    keep = np.ones(len(tt), bool); keep[1:] = (bid[1:] != bid[:-1]) | (ask[1:] != ask[:-1]); keep &= (bid > 0) & (ask >= bid)
    np.savez_compressed(f, t=tt[keep], b=bid[keep], a=ask[keep]); csv[0].unlink(); d.rmdir()
    return w['id'], int(keep.sum())


def main():
    ws = windows(); (H / 'windows.json').write_text(json.dumps(ws, indent=1), encoding='utf-8')
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for i, (k, n) in enumerate(ex.map(fetch, ws)): print(i + 1, len(ws), k, n, flush=True)
    (H / 'windows.json').write_text(json.dumps(ws, indent=1), encoding='utf-8')   # control days actually used
    man = {}
    for w in ws:
        f = OUT / f"{w['id']}.npz"
        if not f.exists(): man[w['id']] = dict(missing=True); continue
        z = np.load(f); t = z['t']
        man[w['id']] = dict(ticks=int(len(t)), first=int(t[0]) if len(t) else None, last=int(t[-1]) if len(t) else None,
                            median_spread=float(np.median(z['a'] - z['b'])) if len(t) else None, bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    (H / 'data/MANIFEST.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    tot = sum(v.get('bytes', 0) for v in man.values()); print('DONE windows', len(ws), 'missing', sum(1 for v in man.values() if v.get('missing')), 'MB', round(tot / 1e6, 1), flush=True)


if __name__ == '__main__':
    main()
