"""Owner 2026-12-05: "let's try to add [Noise Area] to profile with all rules and guards and see how it effects the stats and ftmo pass rate".
Profile AS BUILT = Best 1-Step BEST1STEP-20261204B / Ready for FTMO (12 EAs incl. Morning Momentum, every EA 0.5%, Nasdaq factor 1, guard floor buffer OFF,
reward withdrawals accepted) = stream INPUTS-NEWNF.json of `Best 1-Step Add Morning Momentum 2026-12-04/guard2.py` (weekend / holiday flat already applied).
Lane NA = Noise Area paper rules, USTEC, native Model 4 ledger `Noise Area Paper Raw 2026-12-04/native/nw-USTEC-PAPER-all` (entries / exits; sizing replaced).
The guard needs a stop on every entry and the paper strategy has none. ASSUMPTION (declared before any sim): protective stop at the OPPOSITE noise band at the
entry check (long: Lower = min(Open, prior close) x (1 - sigma_k); short: Upper), i.e. the paper's own reversal level, recomputed here from the M1 bars with the
EA's exact definitions (14 valid days, 09:30 NY open, prior close = last bar before 16:00, check bars ending HH:00 / HH:30). A trade whose M1 path touches the stop
(long: bid low; short: bid high + recorded spread) before its native exit is closed AT the stop (or at the bar open on a gap); its later native re-entry is kept
as is. 1R = |fill - stop|. Sizing then = the guard's per-entry risk (0.5%), not the paper's notional. This is a replay, not a native run of a stopped EA.
Marks every 5 minutes from M1 bid closes; weekend / holiday flat transform as earlier lanes. Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import gzip, importlib.util, json, statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; MOMD = B / 'Best 1-Step Add Morning Momentum 2026-12-04'; NA = B / 'Noise Area Paper Raw 2026-12-04'
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def nth_sunday(y, m, n):
    d = datetime(y, m, 1, tzinfo=timezone.utc); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(days=7 * (n - 1))


def ny(ts):
    u = datetime.fromtimestamp(ts, timezone.utc); dst = nth_sunday(u.year, 3, 2) + timedelta(hours=7) <= u < nth_sunday(u.year, 11, 1) + timedelta(hours=6)
    return u - timedelta(hours=4 if dst else 5)


def tables(m):
    """Per NY weekday: open (09:30 bar), last16 (last bar 09:30-15:59), check closes (bars ending 10:00..15:30)."""
    days = {}
    for t, o, c in zip(m[:, 0].astype(np.int64), m[:, 1], m[:, 4]):
        d = ny(int(t))
        if d.weekday() > 4: continue
        k = d.date(); mn = d.hour * 60 + d.minute; e = days.setdefault(k, dict(o=None, last=None, cl=[None] * 12))
        if mn == 570: e['o'] = float(o)
        if 570 <= mn < 960: e['last'] = float(c)
        x = mn + 1
        if 600 <= x <= 930 and (x - 600) % 30 == 0 and e['cl'][(x - 600) // 30] is None: e['cl'][(x - 600) // 30] = float(c)
    return days


def bands(days, keys, idx, k):
    ti = idx; e = days[keys[ti]]
    pj = ti - 1
    while pj >= 0 and not days[keys[pj]]['last']: pj -= 1
    prior = days[keys[pj]]['last']; s = 0.0; used = 0; j = ti - 1
    while j >= 0 and used < 14:
        f = days[keys[j]]
        if f['o'] and all(v is not None for v in f['cl']): s += abs(f['cl'][k] / f['o'] - 1); used += 1
        j -= 1
    sig = s / used
    return max(e['o'], prior) * (1 + sig), min(e['o'], prior) * (1 - sig), e['cl'][k]


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MOMD / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'))
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; meta = {k: v for k, v in base.items() if k != 'candidates'}
    m = np.load(B / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); bt = m[:, 0].astype(np.int64)
    days = tables(m); keys = sorted(days); kix = {k: i for i, k in enumerate(keys)}
    T = sorted(json.loads(gzip.open(NA / 'native' / 'nw-USTEC-PAPER-all' / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    cls = W.sym_class('USTEC'); out = []; st = Counter(); ppl = []
    for i, t in enumerate(T):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        side = 1 if t['side'] == 'Long' else -1; d = ny(op); chk = d.replace(second=0, minute=(d.minute // 30) * 30); k = (chk.hour * 60 + chk.minute - 600) // 30
        if not (0 <= k < 12): st['bad_check'] += 1; continue
        up, lo, c = bands(days, keys, kix[d.date()], k)
        if (side > 0 and not c > up) or (side < 0 and not c < lo): st['signal_mismatch'] += 1
        stop = lo if side > 0 else up; fill = t['open_price']; dist = (fill - stop) * side
        if dist <= 0: st['stop_wrong_side'] += 1; continue
        mv = side * (t['close_price'] - fill); p = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 else 1.0; ppl.append(p)
        a = np.searchsorted(bt, op - op % 60, 'left'); b = np.searchsorted(bt, cl - cl % 60, 'right'); exitp, exitt = t['close_price'], cl
        for j in range(a, b):
            if bt[j] < op - op % 60: continue
            sp = m[j, 6] * 0.01
            if side > 0 and m[j, 3] <= stop: exitp = min(stop, m[j, 1]) if bt[j] > op else stop; exitt = int(bt[j]) + 30; break
            if side < 0 and m[j, 2] + sp >= stop: exitp = max(stop, m[j, 1] + sp) if bt[j] > op else stop; exitt = int(bt[j]) + 30; break
        hit = exitt != cl
        st['stopped' if hit else 'not_stopped'] += 1
        exitt = min(max(exitt, op + 1), cl)
        ug = side * (exitp - fill) * p; ucm = t['commission'] / t['volume']; usw = (t['swap'] / t['volume']) if not hit else 0.0
        if not (t0 <= op < t1): continue
        marks = []
        for mm in range(op - op % 300 + 300, min(exitt, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, (float(m[q, 4]) - fill) * side * p])
        cnd = dict(id=f'noise-area|{i}', ea='noise-area', symbol='USTEC', position_id=i, op=op, cl=exitt if exitt < t1 else None, side=t['side'], open_price=fill,
                   unit_risk=dist * p, source_volume=1.0, entry_unit_cost=ucm, unit_gross=ug, unit_commission=ucm, unit_swap=usw, marks=marks, stop_hit=hit,
                   end_censored=False, sl=None, tp=None, source_forced_close_epoch=None, close_price=exitp)
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, exitt, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; cnd.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(cnd)
    dist_pct = [c['unit_risk'] / c['open_price'] * 100 for c in out]
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); nas = defaultdict(float); d_ = defaultdict(float)
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper().startswith('USTEC'): nas[day(c['cl'])] += R(c)
    for c in out: d_[day(c['cl'])] += R(c)
    ks = sorted(set(d_) | set(prof)); kn = sorted(set(d_) | set(nas))
    info = dict(transform=dict(st), dollars_per_point_per_lot=round(statistics.median(ppl), 4), trades=len(out), per_month=round(len(out) / 60, 2),
                per_weekday=round(len(out) / (60 * 21.74), 2), r=round(sum(R(c) for c in out), 1), win=round(sum(R(c) > 0 for c in out) / len(out), 4),
                stop_pct_of_price=dict(median=round(statistics.median(dist_pct), 3), p10=round(float(np.percentile(dist_pct, 10)), 3), p90=round(float(np.percentile(dist_pct, 90)), 3)),
                daily_corr_with_profile=round(statistics.correlation([d_.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
                daily_corr_with_profile_ustec=round(statistics.correlation([d_.get(k, 0) for k in kn], [nas.get(k, 0) for k in kn]), 3))
    txt = json.dumps(dict(meta, candidates=base['candidates'] + out), separators=(',', ':'))
    (H / 'INPUTS-NA.json').write_text(txt, encoding='utf-8'); (H / 'INPUTS-NEWNF.json').write_text((MOMD / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'), encoding='utf-8')
    (H / 'LANE.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


if __name__ == '__main__': build()
