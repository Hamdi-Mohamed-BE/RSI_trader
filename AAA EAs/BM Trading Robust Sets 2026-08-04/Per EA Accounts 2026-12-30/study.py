"""Owner 2026-12-30: "instead of running profile Steady on 1 account, buy a 100k account for each EA and run each on it alone ... find the best risk per trade ...
when each passes or fails (if we fail we buy a new one) ... return in real payout - fees per EA ... compare vs current Steady ... judge on 2025-2026 ... ignore the $400k cap".
FTMO 1-Step $100k, fee $463 (EUR 399) per challenge, NOT refunded; reward every 30 days at 90%; a lost account (challenge or funded) -> buy a new one the next day.
Engine = the Steady one-click engine (Fast Pass search.py -> Best Profile Search sim.py, guard NEW_US2, no 7 entries / 3 losses limit, open-risk cap 2.5%, daily reserve 2.5%,
trailing 10% floor never locks); FTMO-price stream INPUTS-POOL (14 Steady EAs, native FTMO runs + FTMO swaps, weekend / holiday flat).
Risk per EA (same % in challenge and funded) chosen WITHOUT 2025-26: highest mean net (payouts - fees) over 12-month paths started on the 1st of every month 2022-01 -> 2023-12.
Then the judged run: one path 2025-01-01 -> 2026-12-15 per EA at its chosen risk (and, shown for transparency, every risk). Steady one account at 0.5% = the same path engine.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers]  -> RESULTS.json"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; FEE = 463.0; C = 100000
RISKS = [0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02]
NAME = {'range-breakout-gold': 'Gold Range Breakout', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'gold-breakout-ql-a': 'Gold Channel Breakout', 'btc-gold-breakout-ql': 'BTC Channel Breakout',
        'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'overnight-bias-orb': 'Overnight Bias ORB', 'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi',
        'nq-box-b2': 'NQ Box B2', 'xau-rsi-vwap': 'XAU RSI VWAP', 'twin-mom': 'Morning Momentum', 'donchian-scalper-xau': 'Gold Donchian Scalper',
        'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'us100-selective-orb-v3': 'US100 Selective ORB V3'}
DEV_STARTS = [date(2022 + i // 12, i % 12 + 1, 1) for i in range(24)]
S = None


def setup(roster, risk):
    global S
    sys.path.insert(0, str(B / 'Fast Pass 30 Days 2026-12-29')); import search as S_  # noqa
    S = S_; S.RP[0] = (S.RP[0][0], S.RP[0][0] + "    global CURRISK; CURRISK = RISKF if funded else RISKC\n")
    name = S.stream(roster, False); S.init(name, risk, 0.025, 0.025, 0.025, False); FP = S.F.FP; FP.RISKF = risk; FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = S.F.VARS['NEW_US2']; return FP


def path(FP, d0, d1):
    END = FP.pts(d1); t = FP.pts(d0); ev = []; pays = []; fees = 0.0; lost = 0
    while t < END:
        fees += FEE; FP.PAYS = []; s0 = datetime.fromtimestamp(t, UTC).date(); ch = FP.phase(C, True, t, False, END); d = FP.pday(ch['t']) if ch.get('t') else None
        if ch['status'] != 'passed':
            ev.append(dict(what='challenge', start=str(s0), result='FAILED' if ch['status'] == 'breach' else 'still running', end=str(d) if d else None, kind=ch.get('kind')))
            if ch['status'] != 'breach': break
            lost += 1; t = FP.pts(d + timedelta(days=1)); continue
        ev.append(dict(what='challenge', start=str(s0), result='PASSED', end=str(d), days=(d - s0).days + 1)); tf = FP.pts(d + timedelta(days=3)); FP.PAYS = []
        fu = FP.phase(C, True, tf, True, END); p = [(str(datetime.fromtimestamp(x, UTC).date()), round(v, 2)) for x, v in FP.PAYS]; pays += p
        fd = FP.pday(fu['t']) if fu.get('t') else None
        if fu['status'] == 'breach':
            ev.append(dict(what='funded', start=str(d + timedelta(days=3)), result='LOST', end=str(fd), payouts=len(p), paid=round(sum(v for _, v in p)), kind=fu.get('kind')))
            lost += 1; t = FP.pts(fd + timedelta(days=1)); continue
        ev.append(dict(what='funded', start=str(d + timedelta(days=3)), result='still open', end=str(d1), payouts=len(p), paid=round(sum(v for _, v in p)))); break
    paid = sum(v for _, v in pays)
    return dict(challenges=int(round(fees / FEE)), lost_accounts=lost, fees=fees, payouts=len(pays), paid=round(paid), net=round(paid - fees), events=ev, pay_list=pays)


def job(a):
    ea, risk = a; FP = setup([ea] if ea != 'STEADY' else S_STEADY(), risk)
    dev = [path(FP, d, d + timedelta(days=365)) for d in DEV_STARTS]
    main = path(FP, date(2025, 1, 1), date(2026, 12, 15))
    return ea, risk, dict(dev_mean_net=round(sum(x['net'] for x in dev) / len(dev)), dev_mean_lost=round(sum(x['lost_accounts'] for x in dev) / len(dev), 2),
                          dev_pass=round(sum(1 for x in dev if any(e['result'] == 'PASSED' for e in x['events'])) / len(dev) * 100, 1), main=main)


def S_STEADY():
    sys.path.insert(0, str(B / 'Fast Pass 30 Days 2026-12-29')); import search as S_  # noqa
    return S_.STEADY


if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    jobs = [(ea, r) for ea in NAME for r in RISKS] + [('STEADY', 0.005)]
    out = defaultdict(dict)
    with ProcessPoolExecutor(W) as ex:
        for ea, r, res in ex.map(job, jobs):
            out[ea][str(r)] = res; m = res['main']; print(f"{ea:38s} {r:.4f} dev net {res['dev_mean_net']:>8} | 2025-26 ch {m['challenges']} lost {m['lost_accounts']} pays {m['payouts']} paid {m['paid']} net {m['net']}", flush=True)
    pick = {ea: max(v, key=lambda r: v[r]['dev_mean_net']) for ea, v in out.items() if ea != 'STEADY'}
    (H / 'RESULTS.json').write_text(json.dumps(dict(results=out, pick=pick), indent=1, default=float))
