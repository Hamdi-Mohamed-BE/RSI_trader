"""Owner 2026-12-26: "show the new profiles changes results since 2026 (how many accounts failed challenges, how many passed, funded, pass rate, average days to pass, average first
payout, win rate, PF ...) + runs since 2024 for each profile". Streams in this folder: CUR_BASE / STD_BASE (old) vs CUR_SW_EMA3 / STD_SW_EMA3 (= the built profiles: Range Breakout instead of EMA3).
Engine = Best Profile Search sim.py, installed guard NEW_US2 + Gold Breakout pending reservations (Range Breakout = market entries, as built), FTMO 1-Step $100k 0.5%, fee $463,
payout every 30 days (90%), on any loss a new challenge starts the next day. (1) single path from 2024-01-01 and from 2026-01-01; (2) every weekday start in 2026 (to 2026-11-30),
each account followed to the data end 2026-12-15. Run from AAA EAs/EA store: uv run --with numpy python "<this>" -> PATHS.json"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / 'Best Profile Search 2026-12-25'))
import sim as RC
RC.S = H
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;")]
FEE = 463; SIZE = 100000; DAY = 86400


def tstats(tr):
    n = [x[1] for x in tr]; w = [v for v in n if v > 0]; l = [v for v in n if v < 0]; r = [x[1] / x[2] for x in tr if x[2]]
    return dict(trades=len(n), win_pct=round(100 * len(w) / len(n), 1) if n else None, PF=round(sum(w) / -sum(l), 2) if l else None, R=round(sum(r), 1), net=round(sum(n)))


def path(FP, start, END):
    ev = []; pays = []; fees = 0; t = FP.pts(start); n = 0; trades = []
    while t < END:
        n += 1; fees += FEE; FP.TR = []; ch = FP.phase(SIZE, True, t, False, END); trades += FP.TR
        if ch['status'] != 'passed':
            d = FP.pday(ch['t']) if ch.get('t') else None
            ev.append(dict(n=n, phase='challenge', start=FP.pday(t).isoformat(), result='FAILED' if ch['status'] == 'breach' else 'still running', date=d and d.isoformat()))
            if ch['status'] != 'breach': break
            t = FP.pts(d + timedelta(days=1)); continue
        pd_ = FP.pday(ch['t']); ev.append(dict(n=n, phase='challenge', start=FP.pday(t).isoformat(), result='PASSED', date=pd_.isoformat(), days=(pd_ - FP.pday(t)).days + 1))
        tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; FP.TR = []; fu = FP.phase(SIZE, True, tf, True, END); trades += FP.TR
        for tt, p in FP.PAYS: pays.append(dict(account=n, date=FP.pday(tt).isoformat(), payout=round(p), day_of_funded=round((tt - tf) / DAY)))
        ev.append(dict(n=n, phase='funded', start=FP.pday(tf).isoformat(), result='LOST' if fu['status'] == 'breach' else 'alive at data end', date=FP.pday(fu['t']).isoformat() if fu['status'] == 'breach' else None,
                       payouts=len(FP.PAYS), paid=round(sum(p for _, p in FP.PAYS))))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    ch = [e for e in ev if e['phase'] == 'challenge']; fu = [e for e in ev if e['phase'] == 'funded']; paid = sum(p['payout'] for p in pays)
    return dict(challenges_bought=n, challenges_failed=sum(e['result'] == 'FAILED' for e in ch), challenges_passed=sum(e['result'] == 'PASSED' for e in ch),
                funded_lost=sum(e['result'] == 'LOST' for e in fu), funded_alive=sum(e['result'] != 'LOST' for e in fu), days_to_pass=[e['days'] for e in ch if 'days' in e],
                payouts=len(pays), first_payout=pays[0] if pays else None, avg_payout=round(paid / len(pays)) if pays else 0, paid=paid, fees=fees, net=paid - fees,
                trades=tstats(trades), events=ev, payout_list=pays)


def starts2026(FP, END):
    res = []
    for d in (date(2026, 1, 1) + timedelta(days=i) for i in range((date(2026, 12, 1) - date(2026, 1, 1)).days)):
        if d.weekday() >= 5: continue
        t0 = FP.pts(d); ch = FP.phase(SIZE, True, t0, False, END); r = dict(start=d.isoformat(), challenge=ch['status'])
        if ch['status'] == 'passed':
            pd_ = FP.pday(ch['t']); r['days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3))
            if tf < END:
                FP.PAYS = []; fu = FP.phase(SIZE, True, tf, True, END); r['funded'] = fu['status']; r['payouts'] = [round(p) for _, p in FP.PAYS]
        res.append(r)
    n = len(res); P = [r for r in res if r['challenge'] == 'passed']; F = [r for r in res if r['challenge'] == 'breach']; d = sorted(r['days'] for r in P); fp = [r['payouts'][0] for r in P if r.get('payouts')]
    return dict(starts=n, passed=len(P), failed=len(F), still_running=n - len(P) - len(F), pass_pct=round(100 * len(P) / n, 1), fail_pct=round(100 * len(F) / n, 1),
                days_to_pass_avg=round(sum(d) / len(d), 1) if d else None, days_to_pass_median=d[len(d) // 2] if d else None,
                funded_lost=sum(r.get('funded') == 'breach' for r in P), got_first_payout=len(fp), first_payout_avg=round(sum(fp) / len(fp)) if fp else None,
                first_payout_median=sorted(fp)[len(fp) // 2] if fp else None)


if __name__ == '__main__':
    out = {}
    for k in sys.argv[1:] or ['CUR_BASE', 'CUR_SW_EMA3', 'STD_BASE', 'STD_SW_EMA3']:
        F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
        out[k] = dict(path2024=path(FP, date(2024, 1, 1), END), path2026=path(FP, date(2026, 1, 1), END), starts2026=starts2026(FP, END))
        for p in ('path2024', 'path2026'):
            x = out[k][p]; print(k, p, {a: x[a] for a in ('challenges_bought', 'challenges_failed', 'challenges_passed', 'funded_lost', 'payouts', 'paid', 'net', 'days_to_pass', 'trades')}, flush=True)
        print(k, 'starts2026', out[k]['starts2026'], flush=True)
        (H / 'PATHS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
