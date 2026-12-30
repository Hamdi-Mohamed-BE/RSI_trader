"""Fast Pass 30 Days search (PLAN.md). Challenge-only FTMO 1-Step $100k replay, every weekday start 2022-01-03 -> 2025-12-15.
python search.py A|B [workers]   -> RESULTS.json (one entry per variant), search.log
Run from AAA EAs/EA store: uv run --with numpy python "<this>" A 8"""
import hashlib, importlib.util, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; SW = B / 'Profiles Swap NightFollow 2026-12-29'; DAY = 86400
s = importlib.util.spec_from_file_location('hs', SW / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
RP = [("def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None):\n", "def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None):\n    global CURRISK; CURRISK = 0.005 if funded else RISKC\n"),
      ("lots_for(bal, c, guard); risk", "lots_for(bal, c, guard, CURRISK * RF.get(c['ea'], 1.0)); risk"), ("cap = CURRISK_PLACEHOLDER", "cap = CURRISK_PLACEHOLDER"),
      ("cap = 0.005 * bal; opn", "cap = CURRISK * bal; opn"), ("room = min(0.025 * bal - opn,", "room = min(OPEN * bal - opn,")]
RP = [x for x in RP if 'PLACEHOLDER' not in x[0]]
STEADY = ['range-breakout-gold', 'nasdaq-5m-candle-momentum', 'gold-breakout-ql-a', 'btc-gold-breakout-ql', 'viewer-ndq-nx', 'overnight-bias-orb', 'usdjpy-london-open-momentum',
          'usdjpy-gotobi', 'nq-box-b2', 'xau-rsi-vwap', 'twin-mom', 'donchian-scalper-xau', 'orb-volume-profile-volume-confirmed', 'us100-selective-orb-v3']
POOLD = json.loads((H / 'INPUTS-POOL.json').read_text()); ALL = sorted({c['ea'] for c in POOLD['candidates']})
FIRST = date(2022, 1, 3); STARTS = [FIRST + timedelta(days=i) for i in range((date(2025, 12, 15) - FIRST).days) if (FIRST + timedelta(days=i)).weekday() < 5]
SEG = {'dev': (date(2022, 1, 1), date(2024, 1, 1)), 'val': (date(2024, 1, 1), date(2025, 1, 1)), 'oos': (date(2025, 1, 1), date(2026, 1, 1)), 'all': (date(2022, 1, 1), date(2026, 1, 1))}


def stream(roster, one_a_day):
    key = hashlib.sha1(json.dumps([sorted(roster), one_a_day]).encode()).hexdigest()[:12]; name = f'S{key}'; p = H / f'INPUTS-{name}.json'
    if not p.exists():
        cs = [c for c in POOLD['candidates'] if c['ea'] in roster]
        if one_a_day:
            seen = set(); out = []
            for c in sorted(cs, key=lambda c: c['op']):
                k = (c['ea'], datetime.fromtimestamp(c['op'], timezone.utc).date())
                if k in seen: continue
                seen.add(k); out.append(c)
            cs = out
        p.write_text(json.dumps(dict(POOLD, candidates=cs), separators=(',', ':')), encoding='utf-8')
    return name


F = None


def init(name, riskc, opn, res, latch, lim73, bc=None, rf=None):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + HS.XP + RP; F = SIM.setup(name, 0, 0); FP = F.FP
    FP.LIM73, FP.RES, FP.LATCH, FP.HARD = lim73, res, latch, 0; FP.HC = [0]; FP.TRAIL = True; FP.RISKC = riskc; FP.CURRISK = riskc; FP.OPEN = opn; FP.BC = bc; FP.RF = dict(rf or {}); PF = max([v for e, v in FP.RF.items() if e in ('gold-breakout-ql-a', 'btc-gold-breakout-ql', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily')] or [1.0])
    pend0 = FP.PEND
    def PEND(t, c, live, bal): a, b = pend0(t, c, live, bal); k = FP.CURRISK / 0.005 * PF; return a * k, b * k
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURRISK * FP.RF.get(c['ea'], 1.0) / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    FP.PEND, FP.GBLOT = PEND, GBLOT


def one(d):
    FP = F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    if FP.BC is not None: FP.BESTCAP = FP.BC
    FP.PAYS = []; t0 = FP.pts(d)
    ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'], kind=ch.get('kind'))
    if ch['status'] == 'passed': out['pass_days'] = (FP.pday(ch['t']) - d).days + 1
    return out


def summ(res):
    out = {}
    for k, (a, b) in SEG.items():
        xs = [r for r in res if a <= date.fromisoformat(r['start']) < b]; n = len(xs); 
        if not n: continue
        pdx = sorted(r['pass_days'] for r in xs if r['ch'] == 'passed')
        pct = lambda f: round(100 * sum(1 for r in xs if f(r)) / n, 1)
        out[k] = dict(starts=n, pass_30=pct(lambda r: r.get('pass_days', 999) <= 30), pass_60=pct(lambda r: r.get('pass_days', 999) <= 60), pass_90=pct(lambda r: r.get('pass_days', 999) <= 90),
                      pass_180=pct(lambda r: r.get('pass_days', 999) <= 180), lost=pct(lambda r: r['ch'] == 'breach'), days_median=pdx[len(pdx) // 2] if pdx else None,
                      lost_daily=sum(1 for r in xs if r.get('kind') == 'daily'), lost_maxloss=sum(1 for r in xs if r.get('kind') == 'max loss'))
    return out


def run_variant(label, roster, one_a_day, riskc, opn, res, latch, lim73, W, OUT, bc=None, starts=None, path='RESULTS.json', rf=None):
    if label in OUT: return OUT[label]
    starts = starts or STARTS
    name = stream(roster, one_a_day); cs = json.loads((H / f'INPUTS-{name}.json').read_text())['candidates']; months = (datetime(2026, 12, 15) - datetime(2022, 1, 3)).days / 30.4375
    with ProcessPoolExecutor(W, initializer=init, initargs=(name, riskc, opn, res, latch, lim73, bc, rf)) as ex: r = list(ex.map(one, starts, chunksize=16))
    OUT[label] = dict(roster=sorted(roster), one_a_day=one_a_day, risk=riskc, open_cap=opn, reserve=res, latch=latch, lim73=lim73, best_stop=bc, risk_by_ea=rf, trades=len(cs),
                      per_month=round(len(cs) / months, 1), per_day=round(len(cs) / (months * 21.74), 2), seg=summ(r))
    (H / path).write_text(json.dumps(OUT, indent=1), encoding='utf-8'); g = OUT[label]['seg']
    G = lambda s, k: g.get(s, {}).get(k, float('nan'))
    print(f"{label[:60]:60s} dev30 {G('dev','pass_30'):5.1f} lost {G('dev','lost'):5.1f} | val30 {G('val','pass_30'):5.1f} lost {G('val','lost'):5.1f} | oos30 {G('oos','pass_30'):5.1f} lost {G('oos','lost'):5.1f} | all30 {G('all','pass_30'):5.1f} all60 {G('all','pass_60'):5.1f} lost {G('all','lost'):5.1f}", flush=True)
    return OUT[label]


if __name__ == '__main__':
    st = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 8; P = H / 'RESULTS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    if st == 'A':
        for ea in ALL:
            for r in (0.01, 0.015, 0.02, 0.025): run_variant(f'A {ea} {r*100:.1f}% 1/day', [ea], True, r, max(0.025, r), 0.028, 0.028, False, W, OUT)
    if st == 'B':
        DEC = [e for e in STEADY if e != 'nasdaq-5m-candle-momentum']
        for nm, ros in (('current14', STEADY), ('dec13', DEC), ('pool23', ALL)):
            for r in (0.005, 0.0075, 0.01, 0.0125, 0.015):
                run_variant(f'B {nm} {r*100:.2f}% installed caps', ros, False, r, 0.025, 0.025, 0.025, False, W, OUT)
                run_variant(f'B {nm} {r*100:.2f}% wide caps', ros, False, r, 0.05, 0.028, 0.028, False, W, OUT)
    if st == 'C':
        P = H / 'RESULTS_C.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; DEC = [e for e in STEADY if e != 'nasdaq-5m-candle-momentum']
        for nm, ros in (('dec13', DEC), ('pool23', ALL)):
            for r in (0.005, 0.0075):
                for opn in (0.05, 0.08, 1.0):
                    for rs in (0.028, 0.029):
                        for bc in (None, 1.0):
                            run_variant(f"C1 {nm} {r*100:.2f}% open {'none' if opn >= 1 else f'{opn*100:.0f}%'} reserve {rs*100:.1f}% beststop {'off' if bc else '4.9%'}", ros, False, r, opn, rs, rs, False, W, OUT, bc, path='RESULTS_C.json')
        ok = lambda v: v['seg']['dev']['lost'] <= 25
        best = max((v for k, v in OUT.items() if k.startswith('C1') and ok(v)), key=lambda v: (v['seg']['dev']['pass_30'], -v['seg']['dev']['lost']))
        print('C1 PICK', best['roster'] == sorted(ALL), best['risk'], best['open_cap'], best['reserve'], best['best_stop'], best['seg']['dev'], flush=True)
        DEVS = [d for d in STARTS if d < SEG['val'][0]]; ros = list(best['roster']); cur = best['seg']['dev']; step = 0
        while len(ros) > 1:
            step += 1; cand = []
            for ea in ros:
                rr = [e for e in ros if e != ea]; lab = f"C2 step{step} -{ea} | " + ','.join(sorted(rr))
                v = run_variant(lab, rr, False, best['risk'], best['open_cap'], best['reserve'], best['latch'], False, W, OUT, best['best_stop'], starts=DEVS, path='RESULTS_C.json')
                if ok(v): cand.append((v['seg']['dev']['pass_30'], -v['seg']['dev']['lost'], ea, v))
            if not cand: break
            p30, nl, ea, v = max(cand)
            if (p30, nl) <= (cur['pass_30'], -cur['lost']): break
            ros.remove(ea); cur = v['seg']['dev']; print(f'C2 drop {ea} -> dev30 {p30} lost {-nl}', flush=True)
        run_variant('C2 FINAL | ' + ','.join(sorted(ros)), ros, False, best['risk'], best['open_cap'], best['reserve'], best['latch'], False, W, OUT, best['best_stop'], path='RESULTS_C.json')
    if st == 'D1':
        P = H / 'RESULTS_D.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
        for ea in ALL:
            for r in (0.01, 0.015, 0.02, 0.025, 0.03): run_variant(f'D1 {ea} {r*100:.1f}% all trades', [ea], False, r, max(0.025, r), 0.028, 0.028, False, W, OUT, path='RESULTS_D.json')
    if st == 'D2':
        P = H / 'RESULTS_D.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; CO = json.loads((H / 'RESULTS_C.json').read_text())
        ok = lambda v: v['seg']['dev']['lost'] <= 25
        b = max((v for k, v in CO.items() if k.startswith('C1') and ok(v)), key=lambda v: (v['seg']['dev']['pass_30'], -v['seg']['dev']['lost']))
        caps = (b['open_cap'], b['reserve'], b['latch'], b['best_stop']); print('D2 caps', caps, flush=True)
        DEVS = [d for d in STARTS if d < SEG['val'][0]]; ORDER = list(dict.fromkeys(c['ea'] for c in POOLD['candidates'])); LV = (0.0, 0.0025, 0.005, 0.0075, 0.01, 0.015)
        lvl = {e: 0.005 for e in ORDER}
        def ev(lv, starts, tag):
            ros = [e for e in ORDER if lv[e] > 0]; rf = {e: lv[e] / 0.005 for e in ros}
            lab = f"D2 {tag} | " + ','.join(f"{e}={lv[e]*100:g}" for e in ros)
            return run_variant(lab, ros, False, 0.005, caps[0], caps[1], caps[2], False, W, OUT, caps[3], starts=starts, path='RESULTS_D.json', rf=rf)
        cur = ev(lvl, DEVS, 'dev')['seg']['dev']
        for ps in (1, 2):
            changed = False
            for e in ORDER:
                best = (cur['pass_30'], -cur['lost'], 1, lvl[e])
                for L in LV:
                    if L == lvl[e]: continue
                    tr = dict(lvl, **{e: L})
                    if not any(v > 0 for v in tr.values()): continue
                    g = ev(tr, DEVS, 'dev')['seg']['dev']
                    if g['lost'] <= 25 and (g['pass_30'], -g['lost'], 0, L) > best: best = (g['pass_30'], -g['lost'], 0, L)
                if best[3] != lvl[e]:
                    lvl[e] = best[3]; cur = dict(pass_30=best[0], lost=-best[1]); changed = True
                    print(f'D2 pass{ps} {e} -> {best[3]*100:g}% dev30 {best[0]} lost {-best[1]}', flush=True)
            if not changed: break
        fin = ev(lvl, None, 'FINAL'); (H / 'D2_FINAL.json').write_text(json.dumps(dict(levels=lvl, caps=caps, result=fin), indent=1))
    print('DONE', st, flush=True)
