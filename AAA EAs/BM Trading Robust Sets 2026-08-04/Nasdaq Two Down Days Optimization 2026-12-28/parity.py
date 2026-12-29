import gzip, json, sys
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; D = E.Data(); tr = E.run(D, E.RAW, '2020-01-02', '2026-12-24')
nat = json.loads(gzip.open(H.parent / 'Nasdaq Two Down Days Raw 2026-12-28/native/nw-US100.h20-MAIN-all/trades.json.gz').read())
nr = sum(t['net_profit'] for t in nat) / 1000; er = sum(x['r'] for x in tr)
no = {t['open_time'][:10] for t in nat}; eo = {datetime.fromtimestamp(x["op"], timezone.utc).strftime('%Y-%m-%d') for x in tr}
out = dict(native_trades=len(nat), engine_trades=len(tr), native_R=round(nr, 2), engine_R=round(er, 2), same_entry_days=len(no & eo), only_native=sorted(no - eo)[:10], only_engine=sorted(eo - no)[:10],
           passes=bool(abs(len(tr) - len(nat)) <= 0.02 * len(nat) and abs(er - nr) <= 0.05 * abs(nr)))
(H / 'PARITY_v2.json').write_text(json.dumps(out, indent=1)); print(out)
