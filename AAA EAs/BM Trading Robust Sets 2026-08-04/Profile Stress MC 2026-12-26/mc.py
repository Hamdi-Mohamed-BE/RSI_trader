"""Owner 2026-12-26: "run Monte Carlo on the guarded version and new profiles for the last 2025-2026 years, stress test it so hard ... account for the worst cases with an FTMO 1-Step account".
Profiles as built 2026-12-26 (Range Breakout instead of EMA3): Current 12 = CUR_SW_EMA3, Steady 12 = STD_SW_EMA3 (Best 1-Step Add Range Breakout 2026-12-26 streams).
Method (rules frozen here before the first run):
- source = the profile's trades opened in the 101 Monday-to-Monday UTC weeks 2025-01-06 -> 2026-12-14 (2025-2026 only);
- one synthetic path = 362 weeks (2020-01-06 -> 2026-12-14 on the engine calendar), each week drawn with replacement from the source weeks (whole weeks keep the days that lose
  together, weekday / time of day, and the weekend flat); trade times and 5-minute marks shifted by whole weeks;
- stress levels (per trade, on the closed result; losing trades' floating marks scaled too):
  L0 base       plain weekly bootstrap
  L1 cost       + 0.05R extra cost on every trade
  L2 cost+loss  + 0.10R cost, losing trades 1.15x bigger
  L3 HARD       + 0.10R cost, losing trades 1.25x bigger, 15% of winning trades removed (missed fills / refused entries)
  L4 WORST      L3 + half of the weeks drawn only from the worst 25% of 2025-26 weeks (by the profile's own week R)
- engine = Best Profile Search sim.py (installed guard NEW_US2 + Gold Breakout pending reservations; Range Breakout = market entries as built), FTMO 1-Step $100k, 0.5% per trade,
  challenge up to 365 days, funded 3 days after the pass, 12 months, payout every 30 days at 90%, max loss trails the highest EOD balance as the engine models it;
- 6 seeds per level, starts every 3rd weekday 2020-01-06 -> 2025-12-15 of each path (~518 accounts per path, ~3,100 per level). Seed = 20261226 + 1000*level + seed index.
F1 / F2 (added after L0-L4 ran): F1 = the live FTMO slippage measured on the first 10 trades (0.008R); F2 = that + the FTMO-vs-Exness real-tick gap of
FTMO vs Exness 2026-11-24 (2 months, 131 trades: US100 ~0.03R, gold ~0.03R, USDJPY London 0.10R / Gotobi ~0.03R) rounded up per symbol; BTC not measured (0.05 assumed).
Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers] -> MC.json"""
import copy, json, random, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; SRCD = B / 'Best 1-Step Add Range Breakout 2026-12-26'; sys.path.insert(0, str(B / 'Best Profile Search 2026-12-25'))
import sim as RC
RC.S = H
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;")]
PROFILES = {'Current 12': 'CUR_SW_EMA3', 'Steady 12': 'STD_SW_EMA3'}
LEVELS = {'L0 base': dict(cost=0.0, loss=1.0, drop=0.0, tilt=0.0), 'L1 +0.05R cost': dict(cost=0.05, loss=1.0, drop=0.0, tilt=0.0),
          'L2 +0.10R cost, losses x1.15': dict(cost=0.10, loss=1.15, drop=0.0, tilt=0.0),
          'L3 HARD: +0.10R, losses x1.25, 15% wins removed': dict(cost=0.10, loss=1.25, drop=0.15, tilt=0.0),
          'L4 WORST: L3 + half the weeks from the worst 25%': dict(cost=0.10, loss=1.25, drop=0.15, tilt=0.5),
          # added 2026-12-26 after the owner connected the FTMO account (FTMO Live Costs 2026-12-26): measured FTMO levels
          'F1 FTMO live slippage only: +0.01R': dict(cost=0.01, loss=1.0, drop=0.0, tilt=0.0),
          'F2 FTMO measured: slippage + FTMO price gap per symbol': dict(cost=0.05, loss=1.0, drop=0.0, tilt=0.0,
              sym={'USTEC': 0.04, 'XAUUSD': 0.04, 'USDJPY': 0.07, 'BTCUSD': 0.05})}
SEEDS = 6; SIZE = 100000; DAY = 86400; UTC = timezone.utc
W0 = datetime(2025, 1, 6, tzinfo=UTC).timestamp(); NW = 101; T0 = datetime(2020, 1, 6, tzinfo=UTC).timestamp(); NT = 362


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def synth(stream, lvl, si):
    base = json.loads((SRCD / f'INPUTS-{stream}.json').read_text()); meta = {k: v for k, v in base.items() if k != 'candidates'}; P = LEVELS[lvl]
    rng = random.Random(20261226 + 1000 * list(LEVELS).index(lvl) + si); weeks = defaultdict(list)
    for c in base['candidates']:
        w = int((c['op'] - W0) // (7 * DAY))
        if 0 <= w < NW: weeks[w].append(c)
    wr = sorted(range(NW), key=lambda w: sum(R(c) for c in weeks[w])); worst = wr[:NW // 4]; out = []
    for j in range(NT):
        w = rng.choice(worst) if P['tilt'] and rng.random() < P['tilt'] else rng.randrange(NW); s = T0 + j * 7 * DAY - (W0 + w * 7 * DAY)
        for c in weeks[w]:
            r = R(c)
            if P['drop'] and r > 0 and rng.random() < P['drop']: continue
            x = copy.deepcopy(c); x['id'] = f"{c['id']}|w{j}"; x['op'] = c['op'] + s; x['cl'] = c['cl'] + s if c['cl'] else None
            x['marks'] = [[mt + s, mv] for mt, mv in c.get('marks', [])]
            if P['loss'] != 1.0 and r < 0:
                x['unit_commission'] += (P['loss'] - 1.0) * r * c['unit_risk']; x['marks'] = [[mt, mv * P['loss'] if mv < 0 else mv] for mt, mv in x['marks']]
            x['unit_commission'] -= P.get('sym', {}).get(c['symbol'], P['cost']) * c['unit_risk']
            if x['cl'] is None or x['cl'] >= meta['year_end_exclusive_epoch'] or x['op'] < meta['year_begin_epoch']: continue
            out.append(x)
    out.sort(key=lambda c: (c['op'], c['ea'])); k = f'MC_{stream}_{list(LEVELS).index(lvl)}_{si}'
    (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(meta, candidates=out, _note=f'{stream} {lvl} seed {si}'), separators=(',', ':')), encoding='utf-8')
    return k, dict(trades=len(out), R=round(sum(R(c) for c in out), 1))


F = None


def init(k):
    global F
    RC.S = H; F = RC.setup(k, 0, 0)


def day_stats(tr, C):
    bal = C; low = C; d = defaultdict(float)
    for t, net, rk, ea in sorted(tr): bal += net; low = min(low, bal); d[datetime.fromtimestamp(t, UTC).date()] += net
    return round(100 * (low - C) / C, 2), round(100 * min(d.values()) / C, 2) if d else 0.0


def one(d):
    FP = F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []; FP.TR = []; END = FP.pts(FP.END)
    t0 = FP.pts(d); ch = FP.phase(SIZE, True, t0, False, min(t0 + 365 * DAY, END)); low, wd = day_stats(FP.TR, SIZE)
    out = dict(start=d.isoformat(), ch=ch['status'], ch_low=low, ch_worst_day=wd)
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = tf + 365 * DAY
    if tend > END: out['funded_full'] = False; return out
    FP.PAYS = []; FP.TR = []; fu = FP.phase(SIZE, True, tf, True, tend); flow, fwd = day_stats(FP.TR, SIZE)
    out.update(funded_full=True, fu=fu['status'], fu_lost_day=round((fu['t'] - tf) / DAY) if fu['status'] == 'breach' else None, fu_worst_day=fwd,
               pays=[(round((t - tf) / DAY), round(p)) for t, p in FP.PAYS])
    return out


def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None


def summ(res):
    n = len(res); P = [x for x in res if x['ch'] == 'passed']; ps = [x['pass_days'] for x in P]; f = [x for x in P if x.get('funded_full')]
    tot = [sum(p for _, p in x['pays']) for x in f]; fp = [x['pays'][0] for x in f if x['pays']]
    return dict(accounts=n, pass_pct=round(100 * len(P) / n, 1), challenge_lost_pct=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1),
                not_passed_in_365d_pct=round(100 * sum(x['ch'] not in ('passed', 'breach') for x in res) / n, 1),
                pass_within_30_60_90_180=[round(100 * sum(p <= k for p in ps) / n, 1) for k in (30, 60, 90, 180)],
                pass_days_p10_p25_p50_p75_p90_p95=[q(ps, p) for p in (.1, .25, .5, .75, .9, .95)],
                challenge_lowest_balance_pct_p50_p95_p99_worst=[q([-x['ch_low'] for x in res], p) for p in (.5, .95, .99)] + [max(-x['ch_low'] for x in res)],
                challenge_worst_day_pct_p50_p95_p99_worst=[q([-x['ch_worst_day'] for x in res], p) for p in (.5, .95, .99)] + [max(-x['ch_worst_day'] for x in res)],
                funded_accounts=len(f), funded_lost_12m_pct=round(100 * sum(x['fu'] == 'breach' for x in f) / max(1, len(f)), 1),
                funded_lost_before_first_payout_pct=round(100 * sum(x['fu'] == 'breach' and not x['pays'] for x in f) / max(1, len(f)), 1),
                funded_lost_day_p10_p50=[q([x['fu_lost_day'] for x in f if x['fu'] == 'breach'], p) for p in (.1, .5)],
                funded_worst_day_pct_p95_p99_worst=[q([-x['fu_worst_day'] for x in f], p) for p in (.95, .99)] + ([max(-x['fu_worst_day'] for x in f)] if f else [None]),
                first_payout_day_p50_p90=[q([p[0] for p in fp], p) for p in (.5, .9)], first_payout_usd_p10_p50_p90=[q([p[1] for p in fp], p) for p in (.1, .5, .9)],
                paid_12m_usd_p5_p10_p25_p50_p75=[q(tot, p) for p in (.05, .1, .25, .5, .75)], paid_12m_zero_pct=round(100 * sum(t == 0 for t in tot) / max(1, len(tot)), 1),
                any_loss_pct=round(100 * (sum(x['ch'] == 'breach' for x in res) + sum(x.get('fu') == 'breach' for x in P)) / n, 1))


if __name__ == '__main__':
    WK = int(sys.argv[1]) if len(sys.argv) > 1 else 12; OUT = json.loads((H / 'MC.json').read_text()) if (H / 'MC.json').exists() else {}
    starts = [d for d in (date(2020, 1, 6) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 6)).days)) if d.weekday() < 5][::3]
    for lvl in LEVELS:
        for name, stream in PROFILES.items():
            key = f'{name} | {lvl}'
            if key in OUT: continue
            allr = []; paths = []
            for si in range(SEEDS):
                k, info = synth(stream, lvl, si)
                with ProcessPoolExecutor(WK, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, starts, chunksize=10))
                (H / f'INPUTS-{k}.json').unlink(); allr += res; s = summ(res); paths.append(dict(info, pass_pct=s['pass_pct'], lost_pct=s['challenge_lost_pct'], paid_median=s['paid_12m_usd_p5_p10_p25_p50_p75'][3]))
            OUT[key] = dict(summary=summ(allr), per_path=paths); print(key, json.dumps(OUT[key]['summary']), flush=True)
            (H / 'MC.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
    print('done')
