"""Owner 2026-12-30 (Best Plus 16 one-click 0.25% challenge / 0.20% funded): "show me its worst and best days for the full run and worst case scenario so I can be ready".
Engine = search.py (Best Profile Search sim.py + switches), config P1: RC 0.25% / RF 0.20%, open 2.5%, reserve 2.5%, no 7/3, trailing 10% floor, FTMO 1-Step.
1) Full single path from 2022-01-03 (one account, new challenge after any loss, funded 3 days after the pass, payout every 30 d) and the 2026 path, on $100k AND $10k
   (on $10k the 0.01-lot minimum matters: an entry is skipped when 0.01 lot risks > 1.5x the budget; Gold Breakout always trades 0.01).
   Every taken trade is logged -> closed P&L per day (by exit time, UTC), % of the account size: best / worst days, weeks, months, losing streaks, worst peak-to-low.
2) Every weekday start 2022-01-03 -> 2025-12-15 at $10k: pass / lost / funded lost 12 m / 3-year median (the $100k numbers are FINAL.json).
3) Stress: same, every trade -0.04R (FTMO live costs measured worse than the backtest on US100 / gold, Profile Stress MC 2026-12-26 'F2') and -0.10R.
-> DAYS.json.  Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import importlib.util, json, math, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; UTC = timezone.utc; DAY = 86400
s = importlib.util.spec_from_file_location('srch', H / 'search.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
CFG = dict(RC=0.0025, RF=0.002, OPEN=0.025, RES=0.025, LIM73=False, SYMM=3.0, SYMUS=0.02)
TAKE = ("live[c['id']] = dict(lots=lot, risk=risk,", "TAK.append((t, c['id'], lot, bal)); live[c['id']] = dict(lots=lot, risk=risk,")
F = None; CAND = None


def stressed(cost):
    if cost == 0: return 'P18'
    name = f'P18S{int(cost * 100):02d}'; p = H / f'INPUTS-{name}.json'
    if not p.exists():
        d = json.loads((H / 'INPUTS-P18.json').read_text())
        for c in d['candidates']:
            c['unit_gross'] -= cost * c['unit_risk']; c['marks'] = [[t, v - cost * c['unit_risk']] for t, v in c['marks']]   # cost taken from the first mark on (conservative)
        p.write_text(json.dumps(d))
    return name


def init(stream='P18'):
    global F, CAND
    sp = importlib.util.spec_from_file_location('bps_sim', S.BPS / 'sim.py'); SIM = importlib.util.module_from_spec(sp); sp.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + S.XP + [TAKE]; F = SIM.setup(stream, 0, 0); FP = F.FP; FP.TRAIL = True; FP.CURR = 0.005; FP.TAK = []
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURR / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    pend0 = FP.PEND; FP.GBLOT = GBLOT; FP.PEND = lambda t, c, live, bal: tuple(v * FP.CURR / 0.005 for v in pend0(t, c, live, bal))
    S.F = F; S.setcfg(CFG); CAND = {c['id']: c for c in json.loads((H / f'INPUTS-{stream}.json').read_text())['candidates']}


def path(C, start, fee):
    FP = F.FP; S.setcfg(CFG); FP.TAK = []; END = FP.pts(date(2026, 12, 15)); t = FP.pts(start); fees = paid = 0.0; ev = []; trades = []
    while t < END:
        fees += fee; k = len(FP.TAK); ch = FP.phase(C, True, t, False, END); trades += [(x, 'challenge') for x in FP.TAK[k:]]
        ev.append(dict(phase='challenge', start=str(FP.pday(t)), result=ch['status'], end=str(FP.pday(ch['t'])) if ch['t'] else None))
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; k = len(FP.TAK); fu = FP.phase(C, True, tf, True, END); trades += [(x, 'funded') for x in FP.TAK[k:]]
        paid += sum(p for _, p in FP.PAYS)
        ev.append(dict(phase='funded', start=str(FP.pday(tf)), result=fu['status'], end=str(FP.pday(fu['t'])) if fu['t'] else None, payouts=[(str(FP.pday(x)), round(p)) for x, p in FP.PAYS]))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    # closed P&L per exit day, % of the account size
    day = defaultdict(float); phase_of = {}; ntr = defaultdict(int)
    for (tt, cid, lot, bal), ph in trades:
        c = CAND[cid]; pnl = lot * (c['unit_gross'] + c['unit_commission'] + c['unit_swap']); d = datetime.fromtimestamp(c['cl'], UTC).date()
        day[d] += pnl; phase_of[d] = ph; ntr[d] += 1
    days = sorted(day); pct = {d: 100 * day[d] / C for d in days}
    def agg(key):
        a = defaultdict(float)
        for d in days: a[key(d)] += pct[d]
        return a
    wk = agg(lambda d: str(d - timedelta(days=d.weekday()))); mo = agg(lambda d: d.strftime('%Y-%m'))
    eq = peak = 0.0; dd = 0.0; ddp = None; streak = best = 0; sd = None
    for d in days:
        eq += pct[d]; peak = max(peak, eq)
        if peak - eq > dd: dd, ddp = peak - eq, str(d)
        streak = streak + 1 if pct[d] < 0 else 0
        if streak > best: best, sd = streak, str(d)
    top = lambda m, n, rev: [(k, round(v, 2), round(v * C / 100)) for k, v in sorted(m.items(), key=lambda kv: kv[1], reverse=rev)[:n]]  # noqa: E731
    neg = [v for v in pct.values() if v < 0]
    return dict(account=C, start=str(start), events=ev, challenges=int(fees // fee), payouts=round(paid), net=round(paid - fees), trades=len(trades),
                trading_days=len(days), green_days_pct=round(100 * sum(v > 0 for v in pct.values()) / len(days), 1),
                best_days=top({str(d): v for d, v in pct.items()}, 5, True), worst_days=top({str(d): v for d, v in pct.items()}, 5, False),
                days_below=dict({f'<= -{x}%': sum(v <= -x for v in neg) for x in (0.5, 1, 1.5, 2, 2.5)}),
                best_weeks=top(wk, 3, True), worst_weeks=top(wk, 3, False), best_months=top(mo, 3, True), worst_months=top(mo, 5, False),
                losing_months=sum(v < 0 for v in mo.values()), months=len(mo), longest_losing_day_streak=best, streak_ends=sd,
                worst_peak_to_low_pct=round(dd, 2), worst_peak_to_low_usd=round(dd * C / 100), worst_peak_to_low_at=ddp)


def coupled(a):
    C, d = a; FP = F.FP; S.setcfg(CFG); t0 = FP.pts(d)
    ch = FP.phase(C, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(C, True, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def summ(res, C):
    n = len(res); ps = sorted(x['pass_days'] for x in res if x['ch'] == 'passed'); q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None  # noqa: E731
    fu = [x for x in res if x['ch'] == 'passed']; f3 = [x for x in fu if x['full3y']]
    lost12 = [x for x in fu if x['fu_end'] == 'breach' and x['alive_days'] <= 365]; tot = sorted(sum(p for _, p in x['pays']) for x in f3)
    return dict(account=C, starts=n, pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1),
                challenges_lost=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), not_passed_in_365d=round(100 * sum(x['ch'] not in ('passed', 'breach') for x in res) / n, 1),
                days_median=q(ps, .5), days_p90=q(ps, .9), slowest_pass=ps[-1] if ps else None,
                funded_lost_12m=round(100 * len(lost12) / max(len(fu), 1), 1), funded_lost_3y=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / max(len(f3), 1), 1),
                total_3y_median=q(tot, .5), total_3y_p10=q(tot, .1), total_3y_worst=tot[0] if tot else None)


def one_account(W, C, fee):   # 2026-12-30 owner "show me same results on 25k": python days.py <workers> <account> <fee> -> DAYS<k>.json
    OUT = {}; P = H / f'DAYS{C // 1000}.json'
    for cost in (0.0, 0.04, 0.10):
        st = stressed(cost); init(st); tag = f'cost+{cost:.2f}R'
        OUT.setdefault('paths', {})[f'{C // 1000}k from2022 {tag}'] = path(C, date(2022, 1, 3), fee)
        if cost == 0: OUT['paths'][f'{C // 1000}k 2026 {tag}'] = path(C, date(2026, 1, 1), fee)
        with ProcessPoolExecutor(W, initializer=init, initargs=(st,)) as ex:
            res = list(ex.map(coupled, [(C, d) for d in S.STARTS], chunksize=16))
        OUT.setdefault('history', {})[f'{tag} {C // 1000}k'] = summ(res, C); P.write_text(json.dumps(OUT, indent=1)); print(tag, OUT['history'][f'{tag} {C // 1000}k'], flush=True)


if __name__ == '__main__' and len(sys.argv) > 3:
    one_account(int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])); print('DONE'); sys.exit(0)
if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 11; OUT = {}
    P = H / 'DAYS.json'
    for cost in (0.0, 0.04, 0.10):
        st = stressed(cost); init(st); tag = f'cost+{cost:.2f}R'
        if cost == 0:
            OUT['paths'] = {f'{C // 1000}k {s_}': path(C, d, fee) for C, fee in ((100000, 463), (10000, 104)) for s_, d in (('from2022', date(2022, 1, 3)), ('2026', date(2026, 1, 1)))}
            P.write_text(json.dumps(OUT, indent=1)); print(json.dumps({k: {x: v[x] for x in ('challenges', 'net', 'worst_days', 'worst_peak_to_low_pct')} for k, v in OUT['paths'].items()}), flush=True)
        with ProcessPoolExecutor(W, initializer=init, initargs=(st,)) as ex:
            for C in ((10000,) if cost == 0 else (100000, 10000)):
                res = list(ex.map(coupled, [(C, d) for d in S.STARTS], chunksize=16)); OUT.setdefault('history', {})[f'{tag} {C // 1000}k'] = summ(res, C)
                P.write_text(json.dumps(OUT, indent=1)); print(tag, C, OUT['history'][f'{tag} {C // 1000}k'], flush=True)
        if cost > 0:
            OUT.setdefault('stress_paths', {})[tag] = {f'{C // 1000}k from2022': {k: v for k, v in path(C, date(2022, 1, 3), fee).items() if k in ('events', 'challenges', 'payouts', 'net', 'worst_days', 'worst_peak_to_low_pct', 'worst_months')}
                                                       for C, fee in ((100000, 463), (10000, 104))}
            P.write_text(json.dumps(OUT, indent=1))
    print('DONE')
