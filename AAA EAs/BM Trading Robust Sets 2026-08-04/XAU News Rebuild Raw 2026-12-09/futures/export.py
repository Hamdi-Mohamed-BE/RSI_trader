"""READ-ONLY export from the ISOLATED Ava copy: GCEc1 (CME gold continuous) ticks, release -2 h .. +3 h, for every release from 2024-01 and its control day
(windows.json). Saves Common\Files\CalyxAvaGC\<id>.npz: t ms, b, a, l (last), f (flags), v (volume). No orders."""
import hashlib, json, os
from datetime import datetime, timedelta
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
T = H.parents[1] / '_Backtests/MT5-Ava-Futures-20260909/terminal64.exe'
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxAvaGC'; OUT.mkdir(parents=True, exist_ok=True)
assert mt5.initialize(path=str(T), portable=True, timeout=120000), mt5.last_error()
assert 'MT5-Ava-Futures-20260909' in mt5.terminal_info().path
mt5.symbol_select('GCEc1', True)
ws = [w for w in json.loads((H.parent / 'windows.json').read_text(encoding='utf-8')) if w['release_utc'] >= '2024-01']
man = {}
for w in ws:
    r = datetime.fromisoformat(w['release_utc']).replace(tzinfo=None)
    tk = None
    for attempt in range(3):
        tk = mt5.copy_ticks_range('GCEc1', r - timedelta(hours=2), r + timedelta(hours=3), mt5.COPY_TICKS_ALL)
        if tk is not None and len(tk): break
    n = 0 if tk is None else len(tk)
    if n:
        np.savez_compressed(OUT / f"{w['id']}.npz", t=tk['time_msc'].astype(np.int64), b=tk['bid'].astype(float), a=tk['ask'].astype(float),
                            l=tk['last'].astype(float), f=tk['flags'].astype(np.int64), v=tk['volume_real'].astype(float))
        man[w['id']] = dict(ticks=n, trades=int(((tk['flags'] & 8) > 0).sum()), sha256=hashlib.sha256((OUT / f"{w['id']}.npz").read_bytes()).hexdigest())
    else: man[w['id']] = dict(ticks=0)
    print(w['id'], man[w['id']], flush=True)
(H / 'MANIFEST_AVA.json').write_text(json.dumps(man, indent=1)); mt5.shutdown(); print('DONE')
