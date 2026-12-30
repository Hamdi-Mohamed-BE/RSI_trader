r"""Shared Dukascopy real-tick store (owner 2026-12-21: "download same data for the most used assets we have on the profile ... save it" to compare Python sims with MT5).
Assets (Best 1-Step symbols): XAUUSD (dukascopy xauusd), USTEC (usatechidxusd), USDJPY top-up after the Gotobi store (usdjpy; 2016-01 -> 2026-12-04 already in Common\Files\CalyxDuka\USDJPY_*.bin).
Range: 2020-01-01 (owner rule) -> yesterday, one file per UTC day. dukascopy-node 1.52.0 (tools of USDJPY Gotobi PLB Raw 2026-12-08). Ticks kept when bid or ask changed, bid > 0, ask >= bid.
Format (lossless, prices x1000 as integers): Common\Files\CalyxTicks\<SYMBOL>\<YYYY-MM-DD>.npz with t0 (int64 ms), dt (int32 ms deltas), b0 (int64), db (int32 deltas), s (int32 ask - bid).
Read with ticks.py. MANIFEST.json per symbol: ticks, bytes, sha256 per day. python download.py <SYMBOL> [from YYYY-MM-DD] [to YYYY-MM-DD] [workers]"""
import hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent
_BM = H.parent.parent / 'BM Trading Robust Sets 2026-08-04'   # 2026-12-30: study folders may sit in studies/ after the clean-up move
NODE = next(b / 'USDJPY Gotobi PLB Raw 2026-12-08/tools/node_modules/dukascopy-node/dist/cli/index.js' for b in (_BM / 'studies', _BM) if (b / 'USDJPY Gotobi PLB Raw 2026-12-08').exists())
ROOT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxTicks'; TMP = H / 'tmp'
DUKA = {'XAUUSD': 'xauusd', 'USTEC': 'usatechidxusd', 'USDJPY': 'usdjpy', 'DE30': 'deuidxeur',
        'BTCUSD': 'btcusd', 'ETHUSD': 'ethusd', 'XAGUSD': 'xagusd', 'EURUSD': 'eurusd', 'UK100': 'gbridxgbp'}   # 2026-12-30 (owner): + BTC ETH silver EURUSD UK100
SCALE = {'EURUSD': 100000, 'XAGUSD': 100000}   # prices x SCALE as integers (default 1000); the file stores 'scale' when it is not 1000
CRYPTO = {'BTCUSD', 'ETHUSD'}                  # trade every day incl. Saturday


def fetch(sym, d):
    out = ROOT / sym / f'{d}.npz'
    if out.exists(): return d, 'cached'
    w = TMP / f'{sym}-{d}'; w.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        for old in w.glob('*.csv'): old.unlink()
        r = subprocess.run(['node', str(NODE), '-i', DUKA[sym], '-from', f'{d}T00:00:00.000Z', '-to', f'{d + timedelta(days=1)}T00:00:00.000Z', '-t', 'tick', '-f', 'csv',
                            '-dir', str(w), '-bs', '10', '-bp', '300', '-r', '5', '-rp', '2000'], capture_output=True, text=True)
        csv = list(w.glob('*.csv'))
        if r.returncode == 0 and csv: break
    else: shutil.rmtree(w, ignore_errors=True); return d, 'FAILED ' + (r.stdout[-150:] + r.stderr[-150:]).replace('\n', ' ')
    if csv[0].stat().st_size == 0: shutil.rmtree(w, ignore_errors=True); return d, 0          # closed day: no file
    df = pd.read_csv(csv[0], usecols=['timestamp', 'askPrice', 'bidPrice'])
    t = df.timestamp.to_numpy(np.int64); b = df.bidPrice.to_numpy(np.float64); a = df.askPrice.to_numpy(np.float64)
    o = np.argsort(t, kind='stable'); t, b, a = t[o], b[o], a[o]
    k = np.ones(len(t), bool); k[1:] = (b[1:] != b[:-1]) | (a[1:] != a[:-1]); k &= (b > 0) & (a >= b); t, b, a = t[k], b[k], a[k]
    shutil.rmtree(w, ignore_errors=True)
    if not len(t): return d, 0
    sc = SCALE.get(sym, 1000); bi = np.round(b * sc).astype(np.int64); ai = np.round(a * sc).astype(np.int64)
    assert np.allclose(bi / sc, b, atol=1e-7) and np.allclose(ai / sc, a, atol=1e-7), f'price precision > 1/{sc}'
    db = np.diff(bi); assert not len(db) or np.abs(db).max() < 2**31, 'delta overflow'
    extra = {} if sc == 1000 else {'scale': np.array([sc])}
    np.savez_compressed(out, t0=t[:1], dt=np.diff(t).astype(np.int32), b0=bi[:1], db=db.astype(np.int32), s=(ai - bi).astype(np.int32), **extra)
    return d, int(len(t))


def main():
    sym = sys.argv[1]; a = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date(2020, 1, 1)
    b = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date.today() - timedelta(days=1); nw = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    (ROOT / sym).mkdir(parents=True, exist_ok=True); days = [a + timedelta(days=i) for i in range((b - a).days + 1)]
    days = [d for d in days if d.weekday() != 5 or sym in CRYPTO]                          # Saturday: markets closed (not crypto)
    if os.environ.get('WEEKDAYS'): days = [d for d in days if str(d.weekday()) in os.environ['WEEKDAYS'].split(',')]   # e.g. WEEKDAYS=0,1 (Mon, Tue)
    with ThreadPoolExecutor(nw) as ex:
        for i, (d, n) in enumerate(ex.map(lambda d: fetch(sym, d), days)): print(sym, i + 1, len(days), d, n, flush=True)
    man = {}
    for f in sorted((ROOT / sym).glob('*.npz')):
        z = np.load(f); man[f.stem] = dict(ticks=int(len(z['dt']) + 1), bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    (H / f'MANIFEST_{sym}.json').write_text(json.dumps(man, indent=0), encoding='utf-8')
    print('DONE', sym, 'days', len(man), 'ticks', sum(v['ticks'] for v in man.values()), 'GB', round(sum(v['bytes'] for v in man.values()) / 1e9, 2), flush=True)


if __name__ == '__main__':
    main()
