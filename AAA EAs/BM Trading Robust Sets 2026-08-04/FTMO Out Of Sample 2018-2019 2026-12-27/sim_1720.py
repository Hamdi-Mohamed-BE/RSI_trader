"""sim_1720.py = 2017-2020 version: streams O17_* (build_1720.py), START from env SIM_FROM (default 2017-10-02 while US100 starts 2017-10; 2017-01-02 after the extra download),
end 2021-01-01; starts up to 180 d before the end; outputs SIM_1720[_<from>].json, graphs/O17_EVENTS[_<from>].png.
FTMO 1-Step $100k simulation of the 2018-2019 out-of-sample streams (build_oos.py), engine = Best Profile Search 2026-12-25/sim.py (guard NEW_US2, corrected pending reservations),
same rules as every FTMO 1-Step result since 2026-12-26: 0.5% risk, fee $463, funded 3 days after the pass, payout every 30 days (90%), new challenge the day after any loss.
Slippage (owner: "use the ftmo costs and slippage"): every trade loses an extra S x 1R (gross and 5-minute marks): S = 0 / 0.008 (measured on the owner's FTMO account, 10 trades) /
0.04 (stress = the FTMO-measured worst case used in Profile Stress MC F2 for US100 / gold).
(1) single path from 2018-01-01 to 2020-01-01, guard ON and OFF, every event;  (2) every weekday challenge start 2018-01-01 -> 2019-07-01: pass <= 180 d / lost / median days;
(3) per-EA and per-year R of the raw stream.  python sim_oos.py [workers]  -> SIM_OOS.json, graphs/OOS_EVENTS.png"""
import importlib.util, json, os, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from bisect import bisect_right
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'
SIZE, FEE = 100000, 463; END_D = date(2021, 1, 1); START = date.fromisoformat(os.environ.get('SIM_FROM', '2017-10-02')); TAG = START.isoformat(); SLIPS = {'S0': 0.0, 'S8': 0.008, 'S40': 0.04}
NAMES = {'CUR': 'Current 12', 'STD': 'Steady 12'}


def make(feed, prof, slip):
    name = f'{feed}_{prof}_{slip}'; p = H / f'INPUTS-{name}.json'
    if not p.exists():
        d = json.loads((H / f'INPUTS-{feed}_{prof}.json').read_text()); s = SLIPS[slip]
        for c in d['candidates']:
            x = s * c['unit_risk']; c['unit_gross'] -= x; c['marks'] = [[t, v - x] for t, v in c.get('marks', [])]
        p.write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    return name


def engine(name):
    s = importlib.util.spec_from_file_location('simv', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM); SIM.S = H
    F = SIM.setup(name, 0, 0); FP = F.FP; FP.SIM_START, FP.END = date(2016, 12, 31), END_D; FP.load()   # fix: daily reset events must start before 2018 (engine default 2020)
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; return FP


def path(name, g):
    FP = engine(name); END = FP.pts(END_D); t = FP.pts(START); n = 0; ev = []; paid = 0.0; npay = 0
    while t < END:
        n += 1; ch = FP.phase(SIZE, g, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': ev.append(dict(date=str(FP.pday(t)), kind='challenge still running at data end', n=n)); break
            d = FP.pday(ch['t']); ev.append(dict(date=str(d), kind='challenge failed', n=n, why=ch.get('kind'))); t = FP.pts(d + timedelta(days=1)); continue
        pd_ = FP.pday(ch['t']); ev.append(dict(date=str(pd_), kind='challenge passed', n=n, days=(pd_ - FP.pday(t)).days + 1))
        tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(SIZE, g, tf, True, END)
        pays = [(str(FP.pday(tt)), round(p)) for tt, p in FP.PAYS]; paid += sum(p for _, p in pays); npay += len(pays)
        if fu['status'] != 'breach': ev.append(dict(date=str(END_D - timedelta(days=1)), kind='funded alive at data end', n=n, payouts=pays)); break
        d = FP.pday(fu['t']); ev.append(dict(date=str(d), kind='funded lost', n=n, payouts=pays, paid=round(sum(p for _, p in pays)), why=fu.get('kind'))); t = FP.pts(d + timedelta(days=1))
    return dict(challenges=n, fees=n * FEE, payouts=npay, paid=round(paid), net=round(paid - n * FEE), events=ev)


def starts_job(a):
    name, g, days = a; FP = engine(name); END = FP.pts(END_D); out = []
    for d in days:
        t = FP.pts(d); ch = FP.phase(SIZE, g, t, False, min(END, FP.pts(d + timedelta(days=180))))
        st = ch['status']; dd = (FP.pday(ch['t']) - d).days + 1 if ch.get('t') else None
        out.append((str(d), st, dd))
    return out


def stats(rows):
    n = len(rows); p = [r for r in rows if r[1] == 'passed']; b = [r for r in rows if r[1] == 'breach']; ds = sorted(r[2] for r in p)
    q = lambda k: round(100 * sum(1 for r in p if r[2] <= k) / n, 1)  # noqa: E731
    return dict(starts=n, pass_30=q(30), pass_60=q(60), pass_90=q(90), pass_180=round(100 * len(p) / n, 1), lost=round(100 * len(b) / n, 1),
                still_running=round(100 * (n - len(p) - len(b)) / n, 1), days_median=ds[len(ds) // 2] if ds else None)


def raw(name):
    d = [c for c in json.loads((H / f'INPUTS-{name}.json').read_text())['candidates'] if c['op'] >= datetime(START.year, START.month, START.day, tzinfo=timezone.utc).timestamp()]; per = defaultdict(lambda: defaultdict(float)); cnt = defaultdict(int); mon = defaultdict(float)
    for c in d:
        r = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']; y = datetime.fromtimestamp(c['op'], timezone.utc).year
        per[c['ea']][y] += r; per['_all'][y] += r; cnt[c['ea']] += 1; mon[datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).strftime('%Y-%m')] += r
    R = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in d]
    return dict(trades=len(d), trades_per_month=round(len(d) / ((END_D - START).days / 30.44), 1), trades_per_day=round(len(d) / ((END_D - START).days * 5 / 7), 2), R=round(sum(R), 1),
                PF=round(sum(v for v in R if v > 0) / -sum(v for v in R if v < 0), 3), win_pct=round(100 * sum(v > 0 for v in R) / len(R), 1),
                positive_months=f"{sum(v > 0 for v in mon.values())}/{len(mon)}",
                per_ea={k: dict(trades=cnt[k], **{str(y): round(v, 1) for y, v in sorted(per[k].items())}) for k in sorted(per) if k != '_all'},
                per_year={str(y): round(v, 1) for y, v in sorted(per['_all'].items())})


def main(workers):
    OUT = {}; days = [d for d in (START + timedelta(days=i) for i in range((date(2020, 7, 1) - START).days)) if d.weekday() < 5]
    chunks = [days[i::workers] for i in range(workers)]
    jobs = [('O17', p, s) for p in ('CUR', 'STD') for s in ('S0', 'S8', 'S40')]
    for f, p, s in jobs:
        name = make(f, p, s); o = OUT[name] = dict(raw=raw(name))
        for g in (True, False):
            o[f"path guard {'ON' if g else 'OFF'}"] = pth = path(name, g)
            with ProcessPoolExecutor(workers) as ex: rows = [r for part in ex.map(starts_job, [(name, g, c) for c in chunks]) for r in part]
            o[f"starts guard {'ON' if g else 'OFF'}"] = st = stats(rows)
            print(name, 'guard', g, 'path', {k: pth[k] for k in ('challenges', 'payouts', 'net')}, 'starts', st, flush=True)
        (H / f'SIM_1720_{TAG}.json').write_text(json.dumps(OUT, indent=1))
    graph(OUT)


def graph(OUT):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    fig, axes = plt.subplots(2, 2, figsize=(16, 10), dpi=130, sharex=True, sharey=True); cols = {'STD': '#2a6fdb', 'CUR': '#e07b12'}
    for r, g in enumerate(('ON', 'OFF')):
        for c, prof in enumerate(('STD', 'CUR')):
            ax = axes[r][c]; name = f'O17_{prof}_S8'; d = [x for x in json.loads((H / f'INPUTS-{name}.json').read_text())['candidates'] if x['op'] >= datetime(START.year, START.month, START.day, tzinfo=timezone.utc).timestamp()]
            rows = sorted(((x['cl'] or x['op']), (x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk']) for x in d)
            xs, ys, acc = [], [], 0.0
            for t, v in rows: acc += v; xs.append(datetime.fromtimestamp(t, timezone.utc)); ys.append(acc)
            ax.plot(xs, ys, color=cols[prof], lw=1.8); p = OUT[name][f'path guard {g}']; st = OUT[name][f'starts guard {g}']
            fails = sum(e['kind'] == 'challenge failed' for e in p['events']); lost = sum(e['kind'] == 'funded lost' for e in p['events'])
            for e in p['events']:
                dd = datetime.fromisoformat(e['date']).replace(tzinfo=timezone.utc); i = max(bisect_right(xs, dd) - 1, 0); yy = ys[i]
                if e['kind'] == 'challenge passed':
                    ax.plot(dd, yy, marker='$Y$', ms=12, color='#18a14a', zorder=5)
                    ax.annotate(f"#{e['n']} pass\n{e['date']}\n{e['days']} d", (dd, yy), xytext=(-4, 16), textcoords='offset points', ha='right', fontsize=7, color='#18a14a')
                elif e['kind'] == 'challenge failed':
                    ax.plot(dd, yy, marker='$X$', ms=12, color='#d62728', zorder=6)
                    ax.annotate(f"#{e['n']} FAIL\n{e['date']}", (dd, yy), xytext=(0, -26), textcoords='offset points', ha='center', fontsize=7, color='#d62728')
                elif e['kind'] == 'funded lost':
                    ax.plot(dd, yy, marker='$X$', ms=13, color='#000', zorder=6)
                    ax.annotate(f"#{e['n']} funded lost\n{e['date']}\n${e['paid']/1000:.0f}k paid", (dd, yy), xytext=(6, -30), textcoords='offset points', ha='left', fontsize=7)
            ax.set_title(f"{NAMES[prof]}, guard {g}: {p['challenges']} challenges, {fails} failed, {lost} funded lost, {p['payouts']} payouts, net ${p['net']:,}\n"
                         f"all weekday starts: pass <=180 d {st['pass_180']}%, lost {st['lost']}%, median {st['days_median']} d", fontsize=9.5, color=cols[prof])
            [ax.axvline(datetime(y, 1, 1, tzinfo=timezone.utc), color='#bbb', lw=0.8, ls=':') for y in (2018, 2019, 2020)]; ax.grid(alpha=0.25)
            for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
            if c == 0: ax.set_ylabel('Cumulative R (whole stream, after 0.008R slippage)')
            if r == 0 and c == 0:
                ax.plot([], [], marker='$Y$', ls='', ms=11, color='#18a14a', label='Y = challenge passed'); ax.plot([], [], marker='$X$', ls='', ms=11, color='#d62728', label='X red = challenge failed')
                ax.plot([], [], marker='$X$', ls='', ms=11, color='#000', label='X black = funded account lost'); ax.legend(loc='upper left', fontsize=9, frameon=True)
    for ax in axes[1]: ax.xaxis.set_major_locator(md.MonthLocator((1, 7))); ax.xaxis.set_major_formatter(md.DateFormatter('%Y-%m'))
    fig.suptitle(f'{START:%d %b %Y} - 31 Dec 2020: FTMO 1-Step $100k, every pass (Y) and fail (X)\n(gold / USDJPY / BTC = FTMO prices, US100 = Dukascopy; FTMO commission + swaps, +0.008R slippage per trade, 0.5% risk)', fontsize=12)
    fig.tight_layout(); (H / 'graphs').mkdir(exist_ok=True); fig.savefig(H / 'graphs' / f'O17_EVENTS_{TAG}.png')


if __name__ == '__main__': main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
