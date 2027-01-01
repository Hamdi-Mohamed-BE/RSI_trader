"""Owner 2027-01-01: "pass rate on monte carlo each check?". FTMO pass rates on Monte Carlo versions of Best Plus 16 as built (SWAP_LONG IN stream, FTMO prices 2022-01-03 -> 2026-12-14).
Rules frozen before the first run:
- one synthetic path = 258 Monday-to-Monday UTC weeks on the 2022-01-03 calendar, each week drawn with replacement from the 258 real weeks (whole weeks keep the days EAs lose together,
  time of day and the weekend flat); trade times and 5-minute marks shifted by whole weeks. Checks (per trade, on the closed result):
  M0 RESAMPLE weeks        plain weekly bootstrap (trade / order luck)
  M1 DROP 10%              + each trade removed with probability 10% (missed fills / refused entries)
  M2 COST                  + extra cost U[0, 0.10R] per trade (average 0.05R)
  M3 RANDOMIZE             M1 + M2 together (pipeline stage-6 randomize)
  M4 CLUMPED               M0 but half of the weeks drawn only from the worst 25% real weeks (losses arriving together)
- 5 seeds per check (seed 20270101 + 100*check + i); starts every 3rd weekday 2022-01-03 -> 2025-12-15 of each path (~350 per path, ~1,750 per check).
- FTMO 2-Step $25k: firm engine (ftmo2step), 0.25% both phases, close at target, challenge <= 365 d, funded 12 months, payouts 30 d, 80%, fee refunded.
- FTMO 1-Step $25k: compare.py one-click P1 (installed guard, 0.25% challenge / 0.20% funded, trailing floor), same windows.
Synthetic streams are written to the Out Of Sample folder (the engines read from there) and deleted after each path. -> MC_PASS.json"""
import copy, json, os, random, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import addc as A
O = A.O; F2, CP = A.F2, A.CP; DAY = 86400; UTC = timezone.utc
CHECKS = {'M0 resample weeks': dict(drop=0, cost=0, tilt=0), 'M1 drop 10% of trades': dict(drop=.10, cost=0, tilt=0), 'M2 extra cost 0-0.10R': dict(drop=0, cost=.10, tilt=0),
          'M3 randomize (drop + cost)': dict(drop=.10, cost=.10, tilt=0), 'M4 clumped (half weeks from worst 25%)': dict(drop=0, cost=0, tilt=.5)}
SEEDS = 5; W0 = datetime(2022, 1, 3, tzinfo=UTC).timestamp(); NW = 258


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def synth(ci, si):
    base = json.loads((O / 'INPUTS-CMP_BP18_IN_SWAP_LONG.json').read_text()); meta = {k: v for k, v in base.items() if k != 'candidates'}; P = list(CHECKS.values())[ci]
    rng = random.Random(20270101 + 100 * ci + si); weeks = defaultdict(list)
    for c in base['candidates']:
        w = int((c['op'] - W0) // (7 * DAY))
        if 0 <= w < NW: weeks[w].append(c)
    worst = sorted(range(NW), key=lambda w: sum(R(c) for c in weeks[w]))[:NW // 4]; out = []
    for j in range(NW):
        w = rng.choice(worst) if P['tilt'] and rng.random() < P['tilt'] else rng.randrange(NW); s = (j - w) * 7 * DAY
        for c in weeks[w]:
            if P['drop'] and rng.random() < P['drop']: continue
            x = copy.deepcopy(c); x['id'] = f"{c['id']}|w{j}"; x['op'] = c['op'] + s; x['cl'] = c['cl'] + s
            x['marks'] = [[mt + s, mv] for mt, mv in c.get('marks', [])]
            if P['cost']: x['unit_commission'] -= rng.uniform(0, P['cost']) * c['unit_risk']
            if x['cl'] >= meta['year_end_exclusive_epoch'] or x['op'] < meta['year_begin_epoch']: continue
            out.append(x)
    out.sort(key=lambda c: (c['op'], c['ea'])); k = f'MCP_BP18_{ci}_{si}'
    (O / f'INPUTS-{k}.json').write_text(json.dumps(dict(meta, candidates=out), separators=(',', ':')), encoding='utf-8')
    return k, dict(trades=len(out), R=round(sum(R(c) for c in out), 1))


def main():
    P = H / 'MC_PASS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    a, b = date(2022, 1, 3), date(2025, 12, 15); days = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5][::3]
    for ci, name in enumerate(CHECKS):
        if name in OUT: continue
        r2, r1, info = [], [], []
        for si in range(SEEDS):
            k, inf = synth(ci, si); info.append(inf)
            with ProcessPoolExecutor(11, initializer=A.init2, initargs=(k,)) as ex:
                r2 += list(ex.map(F2.one, [(d.isoformat(), (.0025, 0, 0, 1), (.0025, 0, 0, 0)) for d in days], chunksize=8))
            with ProcessPoolExecutor(11, initializer=CP.init, initargs=(k, 'IN')) as ex:
                r1 += list(ex.map(CP.one, [(CP.P1, d) for d in days], chunksize=8))
            os.remove(O / f'INPUTS-{k}.json'); print(name, si, inf, flush=True)
        OUT[name] = {'streams': info, '2-Step $25k 0.25%': F2.summ(r2), '1-Step $25k one-click': CP.summ(r1)}
        P.write_text(json.dumps(OUT, indent=1, default=str)); print(name, json.dumps({k: v for k, v in OUT[name].items() if k != 'streams'}, default=str)[:900], flush=True)
    print('DONE')


if __name__ == '__main__': main()
