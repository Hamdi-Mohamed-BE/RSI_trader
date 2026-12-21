"""Merged EA parity: native MERGED_PARITY run ($10k, 1% per slot) vs the separate G7_MAIN / G8_MAIN runs. Match each separate trade to the merged trade of the same slot
(entry comment USDJPY Breakout NYC = G7, USDJPY Breakout Daily = G8) with the same open minute + side + open price; compare close time / close price and R per trade."""
import gzip, json
from pathlib import Path
H = Path(__file__).resolve().parent
L = lambda p: json.loads(gzip.open(p).read())  # noqa: E731
M = L(H / 'native-merged/nw-USDJPY-MERGED_PARITY-all/trades.json.gz')
out = {}
for g, cmt in (('G7', 'USDJPY Breakout NYC'), ('G8', 'USDJPY Breakout Daily')):
    S = L(H / f'native/nw-USDJPY-{g}_MAIN-all/trades.json.gz'); m = [t for t in M if t['entry_comment'] == cmt]
    key = lambda t: (t['open_time'][:16], t['side'], round(t['open_price'], 3))  # noqa: E731
    idx = {}
    for t in m: idx.setdefault(key(t), []).append(t)
    matched = same_close = 0; diffs = []
    for t in S:
        c = idx.get(key(t))
        if not c: diffs.append(('unmatched_separate', t['open_time'], t['side'])); continue
        u = c.pop(0); matched += 1
        if u['close_time'][:16] == t['close_time'][:16] and abs(u['close_price'] - t['close_price']) < 0.0015: same_close += 1
        else: diffs.append(('close_differs', t['open_time'], t['close_time'], u['close_time'], t['close_price'], u['close_price']))
    extra = [(t['open_time'], t['side']) for v in idx.values() for t in v]
    out[g] = dict(separate=len(S), merged_slot=len(m), matched_entries=matched, same_exit=same_close, extra_in_merged=extra, differences=diffs[:20])
    print(g, {k: v for k, v in out[g].items() if k != 'differences'}); [print('  ', d) for d in diffs[:10]]
print('merged trades without a slot comment:', sum(t['entry_comment'] not in ('USDJPY Breakout NYC', 'USDJPY Breakout Daily') for t in M))
(H / 'PARITY_MERGED.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
