"""v1.21 (owner 2026-12-04: the live buy stop is cancelled and re-created every 30 min; "if the same order would be re-created don't create it").
Old journal (Best 1-Step parity NEW, 3y): 24,466 cancels = 17,460 same price with new lots + 6,822 same price + lots (SL/TP only) + 183 level changes.
InpSameLevel 0 = v1.20 (must equal V120 trade for trade), 1 = keep order + lots, move SL/TP, 2 = keep order unchanged (v1.21 default).
Native Model 4, PICK inputs, $100k, same windows as V120 (3y) and PICK all (2019-01-01). Run from AAA EAs/EA store: uv run python "<this>" ea | run | report"""
import collections, gzip, importlib.util, json, re, sys
from pathlib import Path

H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('gbn', H / 'native.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
N.SRC = H / 'EA/Gold Breakout QL v121.mq5'; N.EX5 = N.SRC.with_suffix('.ex5')
CASES = [('V121M0', dict(N.PICK, InpSameLevel='0'), {'3y': '2023-11-28'}), ('V121M1', dict(N.PICK, InpSameLevel='1'), {'3y': '2023-11-28'}),
         ('V121M2', dict(N.PICK, InpSameLevel='2'), {'3y': '2023-11-28'}),
         ('V121M2', dict(N.PICK, InpSameLevel='2'), {'all': '2019-01-01'}), ('V121M1', dict(N.PICK, InpSameLevel='1'), {'all': '2019-01-01'})]


def run():
    for c in CASES:
        if not (H / f'native/nw-XAUUSD-{c[0]}-{list(c[2])[0]}/trades.json.gz').exists(): N.go([c])
    print('V121 DONE', flush=True)


def orders(folder):
    p = folder / 'journal.txt.gz'
    if not p.exists(): return None
    t = gzip.open(p).read().decode('utf-8', 'replace'); c = collections.Counter()
    c['cancels'] = len(re.findall(r'order canceled \[#\d+ (?:buy|sell) stop', t)); c['placed'] = len(re.findall(r'CTrade::OrderSend: (?:buy|sell) stop [\d.]+ XAUUSD at [\d.]+ sl: [\d.]+ tp: [\d.]+ \[done\]', t))
    c['modified'] = len(re.findall(r'CTrade::OrderSend: modify #\d+', t)); return dict(c)


def stats(T):
    T = sorted(T, key=lambda t: t['open_time']); net = sum(t['net_profit'] for t in T); g = sum(t['net_profit'] for t in T if t['net_profit'] > 0); l = -sum(t['net_profit'] for t in T if t['net_profit'] < 0)
    eq = pk = dd = 0.0
    for t in T: eq += t['net_profit']; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(trades=len(T), net=round(net, 2), pf=round(g / l, 3) if l else None, win=round(100 * sum(t['net_profit'] > 0 for t in T) / max(1, len(T)), 1), closed_dd=round(dd, 2))


def report():
    key = lambda t: (t['open_time'], t['side'], t['volume'], round(t['open_price'], 3), t['close_time'], round(t['close_price'], 3), round(t['net_profit'], 2))  # noqa: E731
    L = lambda n: sorted(json.loads(gzip.open(H / f'native/{n}/trades.json.gz').read()), key=lambda t: t['open_time'])  # noqa: E731
    out = {}
    for w, base in (('3y', 'nw-XAUUSD-V120-3y'), ('all', 'nw-XAUUSD-PICK-all')):
        ref = L(base); out[w] = {'v1.20 reference (' + base + ')': dict(stats(ref), orders=orders(H / 'native' / base))}
        for m in ('V121M0', 'V121M1', 'V121M2'):
            f = H / f'native/nw-XAUUSD-{m}-{w}'
            if not (f / 'trades.json.gz').exists(): continue
            x = L(f.name); hs = lambda T: {(t['open_time'][:13], t['side']) for t in T}  # noqa: E731
            out[w][m] = dict(stats(x), orders=orders(f), identical_to_v120=[key(t) for t in x] == [key(t) for t in ref],
                             same_entry_hour_pct=round(100 * len(hs(x) & hs(ref)) / max(1, len(hs(ref))), 1),
                             mean_abs_volume_diff_same_hour=round(sum(abs(a['volume'] - b['volume']) for a, b in zip(x, ref) if a['open_time'][:13] == b['open_time'][:13]) / max(1, len(x)), 4))
    (H / 'V121_PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'ea': N.ea, 'run': run, 'report': report}[sys.argv[1]]()
