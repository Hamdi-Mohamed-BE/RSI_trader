import gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; D = E.Data(); tr = E.run(D, E.RAW)
nat = json.loads(gzip.open(H.parent / 'GBPJPY Monday Raw 2026-12-28/native/nw-GBPJPY.ftm2-MAIN-all/trades.json.gz').read())
nr = sum((t['close_price'] - t['open_price']) / t['open_price'] * 100 - E.COM_R for t in nat); er = float(tr['r'].sum())
out = dict(native_trades=len(nat), engine_trades=int(len(tr['r'])), native_R=round(nr, 2), engine_R=round(er, 2), passes=bool(abs(len(tr['r']) - len(nat)) <= 0.02 * len(nat) and abs(er - nr) <= 0.05 * abs(nr)))
(H / 'PARITY.json').write_text(json.dumps(out, indent=1)); print(out)
