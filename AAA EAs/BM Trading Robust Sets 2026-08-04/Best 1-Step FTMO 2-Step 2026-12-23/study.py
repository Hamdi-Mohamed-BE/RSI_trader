"""2026-12-23 owner: current profile on an FTMO 2-Step account: pass rate, median days, funded payout per 30 days, 3-year income.
Stream = installed Best 1-Step 12 EAs (Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json, 2020-01-01 -> 2026-12-15, 5-minute marks, weekend / holiday flat).
Engine = Multi Firm Funded 2026-11-17/sim_crb.py (no guard; daily rows: closed R, open-trade marks, worst intraday equity). FTMO 2-Step rules (RULES.md there):
phase 1 +10%, phase 2 +5%, >= 4 trading days each, max daily loss 5% of the day-start balance (Prague midnight) incl. floating, max loss 10% static, no time limit,
funded 4 days after passing, 80% split, fee refunded with the first reward; owner rule: first reward after 30 days, then every 30 days, profit withdrawn (balance reset).
Breach = intraday equity touch. Fixed % of the INITIAL balance per trade (engine: R x f). The installed GUARDED build is a 1-Step guard (3% daily, 10% trailing) -
stricter than 2-Step; this file models the no-guard build. Challenge = first attempt only (no rebuy) from every weekday start (history) and MC (2,000 28-day-block paths).
Funded = from day 0 of a funded account, 3 years (1,096 days), until breach. In-sample. python study.py"""
import importlib.util, json, random, statistics
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('crb', B / 'Multi Firm Funded 2026-11-17/sim_crb.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)
M.SRC = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'; M.H = H; M.VAR = '_CUR12'
RISKS = (0.005, 0.0075, 0.01); PATHS = 2000; SEED = 20261223; HZ = 1096; CH_HZ = 365


def challenge(rows, f):
    b = 1.0; ph = 0; nd = 0
    for d, (dc, fl0, mn, fl1, ntr) in enumerate(rows):
        if b + f * mn <= 0.90 + 1e-12 or b - (b + f * mn) >= 0.05 - 1e-12: return ('lost', d + 1)
        b += f * dc; nd += 1 if ntr else 0
        if b - 1 >= (0.10, 0.05)[ph] - 1e-12 and nd >= 4:
            ph += 1; b = 1.0; nd = 0
            if ph == 2: return ('pass', d + 1)
    return ('open', len(rows))


def funded(rows, f, size=1e5):
    b = 1.0; nxt = 30; pays = []; refund = 540 * M.EUR
    for d, (dc, fl0, mn, fl1, ntr) in enumerate(rows[:HZ]):
        if b + f * mn <= 0.90 + 1e-12 or b - (b + f * mn) >= 0.05 - 1e-12: return pays, d + 1
        b += f * dc
        if d + 1 >= nxt:
            if b > 1: pays.append((d + 1, 0.8 * (b - 1) * size + refund)); refund = 0; b = 1.0
            nxt = d + 1 + 30
    return pays, None


def summ(res):
    n = len(res); p = [d for r, d in res if r == 'pass']
    return dict(n=n, pass_30=round(100 * sum(d <= 30 for d in p) / n, 1), pass_60=round(100 * sum(d <= 60 for d in p) / n, 1), pass_90=round(100 * sum(d <= 90 for d in p) / n, 1),
                pass_180=round(100 * sum(d <= 180 for d in p) / n, 1), pass_365=round(100 * len(p) / n, 1), lost=round(100 * sum(r == 'lost' for r, _ in res) / n, 1),
                median_days=statistics.median(p) if p else None, p25_p75=[float(np.percentile(p, 25)), float(np.percentile(p, 75))] if p else None)


def fsumm(out):
    tot = [sum(x for _, x in p) for p, _ in out]; alive = [(e or HZ) for _, e in out]; per = [x for p, _ in out for _, x in p[1:]]
    mo = [t / (a / 30.4375) for t, a in zip(tot, alive)]
    return dict(n=len(out), month_while_alive_median=round(float(np.median(mo)), 0), total_3y_median=round(float(np.median(tot)), 0), total_3y_p25=round(float(np.percentile(tot, 25)), 0),
                total_3y_p75=round(float(np.percentile(tot, 75)), 0), first_year_median=round(float(np.median([sum(x for d, x in p if d <= 365) for p, _ in out])), 0),
                payout_30d_median=round(float(np.median(per)), 0) if per else None, first_payout_median=round(float(np.median([p[0][1] for p, _ in out if p])), 0),
                first_payout_share=round(100 * sum(1 for p, _ in out if p) / len(out), 1), payouts_median=float(np.median([len(p) for p, _ in out])),
                lost_12m=round(100 * sum(1 for _, e in out if e and e <= 365) / len(out), 1), lost_36m=round(100 * sum(1 for _, e in out if e) / len(out), 1),
                median_life_days=float(np.median(alive)))


def main():
    M.build_days(); rows = [tuple(r) for r in json.loads((H / 'DAYS_CUR12.json').read_text())['rows']]
    rnd = random.Random(SEED); nb = len(rows) // 28; paths = []
    for _ in range(PATHS):
        p = []
        while len(p) < HZ: k = rnd.randrange(nb); p.extend(rows[k * 28:(k + 1) * 28])
        paths.append(p[:HZ])
    starts = list(range(0, len(rows) - CH_HZ))           # every calendar day with a full year after it
    out = {}
    for f in RISKS:
        k = f'{f * 100:g}%'
        ch_mc = summ([challenge(p[:CH_HZ], f) for p in paths]); ch_h = summ([challenge(rows[s:s + CH_HZ], f) for s in starts])
        segs = {}
        for name, a, z in (('2020-23', 0, 1444), ('2024', 1444, 1810), ('2025-26', 1810, len(rows) - CH_HZ)):
            segs[name] = summ([challenge(rows[s:s + CH_HZ], f) for s in range(a, min(z, len(rows) - CH_HZ))])
        fu_mc = fsumm([funded(p, f) for p in paths]); fu_h = fsumm([funded(rows[s:], f) for s in range(0, len(rows) - 365, 7)])
        out[k] = dict(challenge_mc=ch_mc, challenge_hist=ch_h, challenge_by_start=segs, funded_mc=fu_mc, funded_hist_starts_with_1y_left=fu_h)
        print(k, json.dumps(out[k]), flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': main()
