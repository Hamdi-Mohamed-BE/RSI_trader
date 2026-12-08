"""Owner 2026-12-05: "with it what was the results of last two months vs without it $". Same window / feed / replay as `Best 1-Step FTMO Two Months 2026-12-04`
(FTMO US100.ftmo real ticks, UTC clock, Model 4, 2026-09-22 -> 2026-11-21, 150 ms). Noise Area paper EA (unchanged, PAPER inputs) run natively; its trades are added
to that study's frozen replay2m.py (guard as built, $10k, 0.5% per EA). Stop for the guard = opposite noise band at the entry check (build.py assumption), recomputed
from the FTMO M1 export; a trade that touches it closes at it. Run from AAA EAs/EA store: uv run --with numpy python "<this>" native | replay"""
import gzip, importlib.util, json, math, os, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; TM = B / 'Best 1-Step FTMO Two Months 2026-12-04'; NAD = B / 'Noise Area Paper Raw 2026-12-04'
OUT = H / 'native-2m'; KEY = 'noise-area'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def native():
    C = load('c2m', B / 'FTMO vs Exness 2026-11-24/compare2m.py'); b = C.harness(); b.ROOT = H; b.OUT = OUT; b.STATUS = OUT / 'status.json'; OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxNoiseArea'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(NAD / 'EA' / 'Noise Area Paper Research EA.ex5', dest / 'noisearea.ex5'); name = 'NA-PAPER-FTMO'
    b.CONFIG.update(model=4, end_date=C.END, periods={'m': C.START}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200,
                    period='M1', expert_dir='CalyxNoiseArea', expert_file='noisearea.ex5', controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': {'InpServerUtcOffsetHours': '0'}}})
    try: b.run_case('US100.ftmo', name, 'm')
    except SystemExit as x: print('run_case exit', x)
    print('NATIVE DONE', flush=True)


def na_trades(R2):
    BL = load('nabuild', H / 'build.py')
    a = np.fromfile(R2.CAL / 'US100_m1.bin', dtype=R2.DT); m = np.stack([a['t'].astype(float), a['o'], a['h'], a['l'], a['c'], a['v'].astype(float), a['s'].astype(float)], 1)
    bt = m[:, 0].astype(np.int64); days = BL.tables(m); keys = sorted(days); kix = {k: i for i, k in enumerate(keys)}
    d = next(OUT.glob('nw-*NA-PAPER-FTMO*')); T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time']); out = []; info = dict(native=len(T), stopped=0, mismatch=0)
    for t in T:
        op, cl = R2.ts(t['open_time']), R2.ts(t['close_time']); side = 1 if t['side'] == 'Long' else -1; n = BL.ny(op); k = (n.hour * 60 + (n.minute // 30) * 30 - 600) // 30
        up, lo, c = BL.bands(days, keys, kix[n.date()], k)
        if (side > 0 and not c > up) or (side < 0 and not c < lo): info['mismatch'] += 1
        stop = lo if side > 0 else up; fill = t['open_price']; cp = t['close_price']; ex = 'native'
        for j in range(np.searchsorted(bt, op - op % 60), np.searchsorted(bt, cl - cl % 60, 'right')):
            sp = m[j, 6] * 0.01
            if (side > 0 and m[j, 3] <= stop) or (side < 0 and m[j, 2] + sp >= stop): cp = stop; cl = int(bt[j]) + 30; ex = 'band stop'; info['stopped'] += 1; break
        mv = (cp - fill) * side; mpp = 1.0; vol = t['volume']
        out.append(dict(ea=KEY, symbol='US100.ftmo', dir=side, op=op, cl=max(cl, op + 1), open=fill, close=cp, vol=vol, gross=mv * mpp * vol, swap=t['swap'] if ex == 'native' else 0.0,
                        move=mv, sl=stop, exit=ex, parts=1, mpp=mpp, rpl=abs(fill - stop) * mpp, gpl=mv * mpp, spl=(t['swap'] if ex == 'native' else 0.0) / vol, cpl=-2 * R2.COMM['US100.ftmo']))
    return out, info


def replay():
    R2 = load('r2m', TM / 'replay2m.py'); base, labels, B_ = R2.prepare(); na, info = na_trades(R2); res = dict(noise_area_lane=info, window='2026-09-22 -> 2026-11-20', account=10000, risk_percent=0.5)
    months = (R2.END - R2.START).days / 30.4375
    for tag, tr in (('WITHOUT', base), ('WITH', base + na)):
        for mode in ('CHALLENGE', 'FUNDED', 'NOGUARD'):
            r = R2.replay(tr, B_, mode); rows = list(r.pop('rows').values()); tot = R2.stats(rows)
            nar = R2.stats([x for x in rows if x['ea'] == KEY]) if tag == 'WITH' else None
            blk = {}
            for x in rows:
                if x['blocked']: blk[x['blocked']] = blk.get(x['blocked'], 0) + 1
            res[f'{tag}|{mode}'] = dict(r, total=dict(tot, signals=len(rows), taken_per_month=round(tot['taken'] / months, 1)), noise_area=nar, blocked=blk)
            print(tag, mode, json.dumps(res[f'{tag}|{mode}'])[:700], flush=True)
    (H / 'LAST2M.json').write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    native() if sys.argv[1] == 'native' else replay()
