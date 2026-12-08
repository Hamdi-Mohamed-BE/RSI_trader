r"""Owner 2026-12-08: "use real data and better data" -> Dukascopy USDJPY real ticks (bid/ask, UTC ms), download approved (dukascopy-node 1.52.0, MIT).
Per month: dukascopy-node CSV -> keep ticks where bid or ask changed -> append <year>.bin (int64 ms, float64 bid, float64 ask) in
MT5 Common\Files\CalyxDuka\ -> delete the CSV. Writes MANIFEST.json (ticks per month, first/last, sha256 of each year file, median spread).
python duka.py <from-year> <to-year> [workers]"""
import hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; NODE = H.parent / 'tools/node_modules/dukascopy-node/dist/cli/index.js'
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxDuka'; OUT.mkdir(parents=True, exist_ok=True); TMP = H / 'tmp'; TMP.mkdir(exist_ok=True)
END = date(2026, 12, 6)


def month(y, m):
    a = date(y, m, 1); b = date(y + (m == 12), m % 12 + 1, 1); b = min(b, END)
    if a >= END: return None
    d = TMP / f'{y}{m:02d}'; d.mkdir(exist_ok=True); part = d / 'part.npy'
    if part.exists(): return part
    for attempt in range(4):
        r = subprocess.run(['node', str(NODE), '-i', 'usdjpy', '-from', a.isoformat(), '-to', b.isoformat(), '-t', 'tick', '-f', 'csv', '-dir', str(d), '-bs', '10', '-bp', '500', '-r', '5', '-rp', '2000'],
                           capture_output=True, text=True)
        csv = list(d.glob('*.csv'))
        if r.returncode == 0 and csv: break
    else: raise RuntimeError(f'{y}-{m}: {r.stdout[-500:]} {r.stderr[-500:]}')
    df = pd.read_csv(csv[0], usecols=['timestamp', 'askPrice', 'bidPrice'])
    t = df.timestamp.to_numpy(np.int64); ask = df.askPrice.to_numpy(np.float64); bid = df.bidPrice.to_numpy(np.float64)
    o = np.argsort(t, kind='stable'); t, ask, bid = t[o], ask[o], bid[o]
    keep = np.ones(len(t), bool); keep[1:] = (bid[1:] != bid[:-1]) | (ask[1:] != ask[:-1])
    keep &= (bid > 0) & (ask >= bid)
    rec = np.empty(int(keep.sum()), dtype=[('t', '<i8'), ('b', '<f8'), ('a', '<f8')]); rec['t'] = t[keep]; rec['b'] = bid[keep]; rec['a'] = ask[keep]
    np.save(part, rec); info = dict(raw=len(t), kept=len(rec), first=int(rec['t'][0]) if len(rec) else None, last=int(rec['t'][-1]) if len(rec) else None,
                                    median_spread_pips=float(np.median(rec['a'] - rec['b']) * 100) if len(rec) else None)
    (d / 'info.json').write_text(json.dumps(info)); csv[0].unlink(); print(y, m, info, flush=True); return part


def main():
    y0, y1 = int(sys.argv[1]), int(sys.argv[2]); w = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    jobs = [(y, m) for y in range(y0, y1 + 1) for m in range(1, 13)]
    with ThreadPoolExecutor(w) as ex: list(ex.map(lambda j: month(*j), jobs))
    man = json.loads((H / 'MANIFEST.json').read_text()) if (H / 'MANIFEST.json').exists() else {}
    for y in range(y0, y1 + 1):
        parts = [TMP / f'{y}{m:02d}/part.npy' for m in range(1, 13) if (TMP / f'{y}{m:02d}/part.npy').exists()]
        if not parts: continue
        f = OUT / f'USDJPY_{y}.bin'; hsh = hashlib.sha256(); n = 0; last = 0
        with open(f, 'wb') as fh:
            for p in parts:
                rec = np.load(p); assert len(rec) == 0 or rec['t'][0] >= last, ('order', p); last = int(rec['t'][-1]) if len(rec) else last
                b = rec.tobytes(); fh.write(b); hsh.update(b); n += len(rec)
        man[str(y)] = dict(file=str(f), ticks=n, bytes=f.stat().st_size, sha256=hsh.hexdigest(),
                           months={p.parent.name: json.loads((p.parent / 'info.json').read_text()) for p in parts})
        for p in parts: p.unlink()
        print('YEAR', y, n, flush=True)
    (H / 'MANIFEST.json').write_text(json.dumps(man, indent=1)); print('DONE', flush=True)


if __name__ == '__main__':
    main()
