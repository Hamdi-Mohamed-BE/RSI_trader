"""Merged EA parity at DEAL level (independent of the report's FIFO entry/exit pairing, which swaps exits when G7 and G8 hold the same side together):
1) MERGED_PARITY (both slots, $10k, 1%/slot, to 2026-12-19) entry deals (minute, side, price) and exit deals (minute, price) == union of G7_MAIN + G8_MAIN deals.
2) Profile runs PROF_G7 / PROF_G8 (one slot each, $100k, 0.5%, to 2026-12-15) trades == G7_MAIN / G8_MAIN trades opened before 2026-12-15 (open, side, prices, close)."""
import gzip, html, json, re
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent


def deals(d):
    b = gzip.open(next(Path(d).glob('*.htm.gz'))).read(); t = b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8', 'ignore')
    j = t.find('>Deals<'); ins, outs = Counter(), Counter()
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[j:], re.S):
        x = [html.unescape(re.sub('<[^>]+>', '', c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        if len(x) == 13 and x[1].isdigit() and x[4] in ('in', 'out'):
            k = (x[0][:16], x[3], x[6]) if x[4] == 'in' else (x[0][:16], x[6])
            (ins if x[4] == 'in' else outs)[k] += 1
    return ins, outs


out = {}
mi, mo = deals(H / 'native-merged/nw-USDJPY-MERGED_PARITY-all')
si, so = Counter(), Counter()
for g in ('G7', 'G8'):
    a, b = deals(H / f'native/nw-USDJPY-{g}_MAIN-all'); si += a; so += b
out['both_slots'] = dict(merged_entries=sum(mi.values()), separate_entries=sum(si.values()), entries_only_merged=sorted((mi - si).elements())[:20], entries_only_separate=sorted((si - mi).elements())[:20],
                         merged_exits=sum(mo.values()), separate_exits=sum(so.values()), exits_only_merged=sorted((mo - so).elements())[:20], exits_only_separate=sorted((so - mo).elements())[:20])
L = lambda p: json.loads(gzip.open(p).read())  # noqa: E731
for g in ('G7', 'G8'):
    P = L(H / f'native-profile/nw-USDJPY-PROF_{g}-all/trades.json.gz'); S = [t for t in L(H / f'native/nw-USDJPY-{g}_MAIN-all/trades.json.gz') if t['open_time'] < '2026-12-15']
    k = lambda t: (t['open_time'][:16], t['side'], round(t['open_price'], 3), t['close_time'][:16], round(t['close_price'], 3))  # noqa: E731
    cp, cs = Counter(map(k, P)), Counter(map(k, S))
    out[f'profile_{g}'] = dict(profile_run=len(P), separate_before_2026_12_15=len(S), identical=sum((cp & cs).values()), only_profile=sorted((cp - cs).elements())[:10], only_separate=sorted((cs - cp).elements())[:10])
(H / 'PARITY_MERGED.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, v in out.items(): print(k, json.dumps(v)[:700])
