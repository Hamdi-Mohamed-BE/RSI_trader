"""Copy of FTMO vs Exness All EAs 2026-12-26/steps.py (same engine, guard ON, 0.5% both phases, starts 2022-01-03 -> 2025-12-15) for Gold Breakout Versions:
step gbv = NAT_FS_CUR / NAT_FS_STD with the gold-breakout-ql-a lane replaced by INPUTS-LANE-<V>.json (2022+). TOG = control (must equal STEPS S5). Output STEPS.json here.
--- original docstring ---
Owner 2026-12-27 "do it all ... for steady profile too": improvement tests on the FTMO-adjusted streams (ftmo_sim.py) for Current 12 and Steady 12.
Step 1 = funded risk 0.3 / 0.4 / 0.5% (challenge always 0.5%): per-trade risk AND the guard's per-entry cap / Gold Breakout lots / pending reservations scale with the funded risk.
Step 2 = leave-one-out of the EAs weak on FTMO prices (Selective V3, ORB VP Volume Confirmed, XAU RSI VWAP) + all three removed.
Each variant: history sim (every weekday start 2020-01-01 -> 2025-12-15, FTMO 1-Step $100k guarded) + single paths from 2020 and 2024 (paths.py rules). -> STEPS.json
python steps.py <step> [workers]"""
import copy, importlib.util, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; SRCD = B / 'Best 1-Step Add Range Breakout 2026-12-26'
WEAK = {'sel': 'us100-selective-orb-v3', 'orbvp': 'orb-volume-profile-volume-confirmed', 'rsi': 'xau-rsi-vwap'}
TRP = ("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
       "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;")
RP = [("def phase(C, guard, t0, funded, t_end):\n", "def phase(C, guard, t0, funded, t_end):\n    global CURRISK; CURRISK = RISKF if funded else 0.005\n"),
      ("lots_for(bal, c, guard); risk", "lots_for(bal, c, guard, CURRISK); risk"), ("cap = 0.005 * bal; opn", "cap = CURRISK * bal; opn")]
_n = [0]


def make(stream, riskf):
    _n[0] += 1; s = importlib.util.spec_from_file_location(f'simx{_n[0]}', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + [TRP] + RP; F = SIM.setup(stream, 0, 0); FP = F.FP; FP.RISKF = riskf; FP.CURRISK = 0.005; FP.TR = []
    pend0 = FP.PEND
    def PEND(t, c, live, bal): a, b = pend0(t, c, live, bal); k = FP.CURRISK / 0.005; return a * k, b * k
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURRISK / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    FP.PEND, FP.GBLOT = PEND, GBLOT
    return F


F = None


def init(stream, riskf):
    global F
    F = make(stream, riskf)


def one(d):
    FP = F.FP; DAY = 86400
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, True, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def stream_without(base, drop):
    name = base + ('' if not drop else '_no_' + '_'.join(sorted(drop))); p = H / f'INPUTS-{name}.json'
    if not p.exists():
        d = json.loads((H / f'INPUTS-{base}.json').read_text()); d['candidates'] = [c for c in d['candidates'] if c['ea'] not in {WEAK[x] for x in drop}]
        p.write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    return name


def run(label, stream, riskf, W, OUT, first=date(2020, 1, 1), pstarts=(('from2020', date(2020, 1, 1)), ('from2024', date(2024, 1, 1)))):
    if label in OUT: return
    s = importlib.util.spec_from_file_location('sm0', BPS / 'sim.py'); SM = importlib.util.module_from_spec(s); s.loader.exec_module(SM)
    s = importlib.util.spec_from_file_location('p0', SRCD / 'paths.py'); P0 = importlib.util.module_from_spec(s); s.loader.exec_module(P0)
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days)) if d.weekday() < 5]
    starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    with ProcessPoolExecutor(W, initializer=init, initargs=(stream, riskf)) as ex: res = list(ex.map(one, starts, chunksize=20))
    Fm = make(stream, riskf); FP = Fm.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = Fm.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15)); paths = {}
    for nm, st in pstarts:
        x = P0.path(FP, st, END); paths[nm] = {k: x[k] for k in ('challenges_bought', 'challenges_failed', 'challenges_passed', 'funded_lost', 'payouts', 'paid', 'fees', 'net', 'days_to_pass', 'first_payout', 'avg_payout', 'trades', 'events')}
    OUT[label] = dict(stream=stream, funded_risk=riskf, history=SM.summ(res), paths=paths); (H / 'STEPS.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
    g = OUT[label]['history']['all starts']; p20, p24 = list(paths.values())[0], paths['from2024']
    print(label, '| pass180', g['pass_180'], 'lost', g['lost'], 'days', g['days_median'], 'fundlost12m', g['funded_lost_12m_pct'], '3y med', round(g['total_3y_median']), 'per month', round(g['per_month_alive_median']),
          '| 2020 path: ch', p20['challenges_bought'], 'failed', p20['challenges_failed'], 'fund lost', p20['funded_lost'], 'pays', p20['payouts'], 'net', p20['net'],
          '| 2024 path: ch', p24['challenges_bought'], 'failed', p24['challenges_failed'], 'fund lost', p24['funded_lost'], 'pays', p24['payouts'], 'net', p24['net'], flush=True)


if __name__ == '__main__':
    step = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 10; OUT = json.loads((H / 'STEPS.json').read_text()) if (H / 'STEPS.json').exists() else {}
    if step == '1':
        for p in ('CUR', 'STD'):
            for r in (0.005, 0.004, 0.003): run(f'S1 {p} funded {r * 100:.1f}%', f'FT_{p}_MEAS', r, W, OUT)
    if step == '3':
        for p in ('CUR', 'STD'):
            for feed in ('EX', 'FT'):
                for suf in ('', '_no3'): run(f'S3 {p} native {feed}{suf}', f'NAT_{feed}_{p}{suf}', 0.005, W, OUT, date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1))))
    if step == '4':   # owner 2026-12-27: FTMO prices only -> steps 1 + 2 redone on the FTMO-native streams (2022 starts)
        F22 = (date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1))))
        for p in ('CUR', 'STD'):
            for r in (0.004, 0.003): run(f'S4 {p} FTMO funded {r * 100:.1f}%', f'NAT_FT_{p}', r, W, OUT, *F22)
            for drop in (['sel'], ['orbvp'], ['rsi']): run(f"S4 {p} FTMO without {'+'.join(drop)}", stream_without(f'NAT_FT_{p}', drop), 0.005, W, OUT, *F22)
    if step == '5':   # 2026-12-27 check B: FTMO prices + FTMO real swaps (NAT_FS_*), installed risk 0.5% both phases
        for p in ('CUR', 'STD'): run(f'S5 {p} FTMO real swaps', f'NAT_FS_{p}', 0.005, W, OUT, date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1)), ('from2026', date(2026, 1, 1))))
    if step == 'gbv':
        FX = B / 'FTMO vs Exness All EAs 2026-12-26'; t22 = datetime(2022, 1, 2, 23, tzinfo=timezone.utc).timestamp()
        for p in ('STD', 'CUR'):
            base = json.loads((FX / f'INPUTS-NAT_FS_{p}.json').read_text())
            for v in (sys.argv[3].split(',') if len(sys.argv) > 3 else ('TOG', 'LONG', 'BOTH', 'DIR', 'REEL')):
                name = f'GBV_{p}_{v}'; ln = [c for c in json.loads((H / f'INPUTS-LANE-{v}.json').read_text()) if c['op'] >= t22]
                d = dict(base, candidates=sorted([c for c in base['candidates'] if c['ea'] != 'gold-breakout-ql-a'] + ln, key=lambda c: (c['op'], c['ea'])), _note=f'{p} with Gold Breakout version {v} (sims.py)')
                (H / f'INPUTS-{name}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
                run(f'{p} {v}', name, 0.005, W, OUT, date(2022, 1, 3), (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1)), ('from2026', date(2026, 1, 1))))
    if step == '2':
        for p in ('CUR', 'STD'):
            for drop in (['sel'], ['orbvp'], ['rsi'], ['sel', 'orbvp', 'rsi']): run(f"S2 {p} without {'+'.join(drop)}", stream_without(f'FT_{p}_MEAS', drop), 0.005, W, OUT)
