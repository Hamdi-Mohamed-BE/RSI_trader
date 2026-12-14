"""XAU News Rebuild Raw 2026-12-09 - runs every frozen case of RULES.md and writes RESULTS.json + ledgers/*.json. python study.py"""
import json, sys, math
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline'))
import engine as E
import robustness as R

SPLIT = dict(dev=('2016-01-08', '2023-12-05'), val=('2023-12-05', '2024-12-05'), oos=('2024-12-05', '2026-12-05'))
START, END = '2016-01-08', '2026-12-05'
LAST12 = ('2025-12-05', '2026-12-05')


def ms(d): return int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() * 1000)


def months(a, b): return (ms(b) - ms(a)) / 86400000 / 30.4375


def weekdays(a, b): return int(np.busday_count(a, b))


def windows():
    cal = {f"{e['kind']}_{e['release_utc'][:10].replace('-', '')}": e for e in json.loads((H / 'calendar.json').read_text(encoding='utf-8'))['events']}
    ws = json.loads((H / 'windows.json').read_text(encoding='utf-8'))
    for w in ws:
        e = cal[w['id'] if w['role'] == 'event' else w['event']]; w['press_conference'] = e.get('press_conference', False)
    return [w for w in ws if w['role'] == 'event'], [w for w in ws if w['role'] == 'control']


def stats(tr, a=START, b=END):
    tr = [d for d in tr if ms(a) <= d['release_ms'] < ms(b)]
    r = [d['r'] for d in sorted(tr, key=lambda d: d['close_ms'])]; n = len(r)
    gw = sum(x for x in r if x > 0); gl = -sum(x for x in r if x < 0)
    out = dict(trades=n, per_month=round(n / months(a, b), 2), per_day=round(n / weekdays(a, b), 3), events=len({d['id'] for d in tr}),
               win_pct=round(100 * sum(x > 0 for x in r) / n, 1) if n else None, pf=round(gw / gl, 3) if gl else None,
               net_r=round(sum(r), 2), avg_r=round(sum(r) / n, 4) if n else None, max_dd_r=round(R.max_drawdown(r), 2),
               worst_r=round(min(r), 2) if r else None, worst_mae_r=round(min(d['mae_r'] for d in tr), 2) if tr else None,
               stops=sum(d['reason'] == 'stop' for d in tr), targets=sum(d['reason'] == 'target' for d in tr), time_exits=sum(d['reason'] == 'time' for d in tr))
    return out


def money(tr, risk=0.005, bal0=10_000.0):
    """0.5% of balance per trade, lots rounded DOWN to 0.01 (skip below), trades of one release share the balance before it; floating low from the MAE."""
    bal = bal0; peak = bal0; dd = 0.0; fdd = 0.0; taken = 0; skipped = 0
    by = {}
    for d in tr: by.setdefault(d['id'], []).append(d)
    for k in sorted(by, key=lambda k: by[k][0]['release_ms']):
        pnl = 0.0; worst = 0.0
        for d in by[k]:
            lots = math.floor(bal * risk / (d['risk'] * 100) / 0.01 + 1e-9) * 0.01
            if lots < 0.01: skipped += 1; continue
            taken += 1; pnl += lots * 100 * d['r'] * d['risk']; worst += lots * 100 * d['mae_r'] * d['risk']
        fdd = max(fdd, (peak - (bal + min(worst, 0))) / peak * 100)
        bal += pnl; peak = max(peak, bal); dd = max(dd, (peak - bal) / peak * 100)
    return dict(final=round(bal, 2), return_pct=round((bal / bal0 - 1) * 100, 2), closed_dd_pct=round(dd, 2), floating_dd_pct=round(fdd, 2), taken=taken, skipped=skipped)


def per(tr, key):
    out = {}
    for d in tr: out.setdefault(key(d), []).append(d)
    return {k: stats(v) | dict(net_r=round(sum(x['r'] for x in v), 2)) for k, v in sorted(out.items())}


def year(d): return datetime.fromtimestamp(d['release_ms'] / 1000, timezone.utc).year


def best5(tr):
    ev = {}
    for d in tr: ev[d['id']] = ev.get(d['id'], 0) + d['r']
    v = sorted(ev.values(), reverse=True); return dict(total=round(sum(v), 2), without_best5=round(sum(v[5:]), 2), best5=[round(x, 2) for x in v[:5]])


def bars_m1():
    x = np.load(H.parent / 'Gold Breakout QL Optimization 2026-12-03/bars/XAUUSD_m1.npy')
    x = x[x[:, 0] >= 1546300800]                    # 2019-01-01 UTC
    tod = x[:, 0] % 86400; x = x[(tod >= 11 * 3600) & (tod < 22 * 3600)]
    return [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in x]


def full(name, tr, ctrl=None, flips=None, bars=None, gate=True):
    s = dict(all=stats(tr), split={k: stats(tr, *v) for k, v in SPLIT.items()}, last12=stats(tr, *LAST12), money=money(tr),
             by_kind=per(tr, lambda d: d['kind']), by_year=per(tr, year), best5=best5(tr))
    if not gate: return s
    r = [d['r'] for d in sorted(tr, key=lambda d: d['close_ms'])]
    cost = [d['cost_r'] + d.get('slip_r', 0) + d['stop_slip_r'] for d in sorted(tr, key=lambda d: d['close_ms'])]
    s['cost_stress'] = R.cost_stress(r, cost) if r else None
    s['mc'] = R.three_monte_carlo(r) if r else None
    if ctrl is not None: s['control_nonevent'] = stats(ctrl)
    if flips: s['random_direction'] = [stats(f) for f in flips]
    if bars and tr:
        q = [dict(open_epoch=d['open_ms'] // 1000, side=d['side'], stop=d['risk'], target=None if d['target'] is None else abs(d['target'] - d['entry']), hold_seconds=(d['close_ms'] - d['open_ms']) // 1000, r=d['r'])
             for d in tr if d['open_ms'] >= 1546300800000]
        s['random_entry'] = R.random_entry_control(q, bars, cost_r=float(np.mean(cost))) if q else None
    a = s['all']; sp = s['split']; mc = s['mc']
    checks = dict(trades_60=a['trades'] >= 60, net_pos=a['net_r'] > 0, pf_115=(a['pf'] or 0) >= 1.15,
                  dev=sp['dev']['net_r'] > 0, val=sp['val']['net_r'] > 0, oos=sp['oos']['net_r'] > 0, best5=s['best5']['without_best5'] > 0,
                  beats_nonevent=ctrl is None or not s['control_nonevent']['trades'] or (a['avg_r'] or -9) > (s['control_nonevent']['avg_r'] or -9),
                  beats_random_dir=not flips or all((a['avg_r'] or -9) > (f['avg_r'] if f['avg_r'] is not None else -9) for f in s['random_direction']),
                  random_entry=(s.get('random_entry') or {}).get('verdict') == 'PASS',
                  cost_2x=(s['cost_stress'] or {}).get('verdict') == 'PASS', mc_resample=bool(mc) and mc['resample']['red_pct'] <= 5.0)
    s['gate'] = dict(checks=checks, verdict='PASS' if all(checks.values()) else 'FAIL')
    print(name, a, s['gate']['verdict'], [k for k, v in checks.items() if not v], flush=True)
    return s


def main():
    ev, ct = windows(); byid = {w['id']: w for w in ev + ct}
    bars = bars_m1(); res = {}; led = H / 'ledgers'; led.mkdir(exist_ok=True)
    for st in ('S1', 'S2', 'S3', 'S4'):
        tr = E.run(st, ev); c = E.run(st, ct)
        flips = [E.flip(tr, byid, 20261209 + k) for k in range(5)]
        res[st] = full(st, tr, c, flips, bars)
        (led / f'{st}.json').write_text(json.dumps(tr), encoding='utf-8'); (led / f'{st}_CTRL.json').write_text(json.dumps(c), encoding='utf-8')
    sens = dict(S1_OFF1=('S1', dict(off=1.0)), S1_OFF3=('S1', dict(off=3.0)), S1_OCO=('S1', dict(oco=True)), S2_M5=('S2', dict(bar_min=5)),
                S3_FIB382=('S3', dict(fib=0.382)), S4_DEC40=('S4', dict(dec_min=40)))
    for st in ('S1', 'S2', 'S3', 'S4'):
        sens[f'{st}_LAT3'] = (st, dict(lat=3000)); sens[f'{st}_SLIP05'] = (st, dict(extra='A'))
    res['sensitivity'] = {}
    for k, (st, o) in sens.items():
        if o.get('extra') == 'A':
            tr = E.run(st, ev, extra=0.0, extra_a=0.5)
        else:
            tr = E.run(st, ev, **o)
        res['sensitivity'][k] = full(k, tr, gate=False); print(k, res['sensitivity'][k]['all'], flush=True)
        (led / f'{k}.json').write_text(json.dumps(tr), encoding='utf-8')
    (H / 'RESULTS.json').write_text(json.dumps(res, indent=1, default=float), encoding='utf-8'); print('DONE')


if __name__ == '__main__':
    main()
