"""Owner 2026-12-27: 2026 per-EA breakdown for Current 12 and Steady 12, FTMO data, + both profile runs in detail.
(1) each EA alone, 2026-01-01 -> 12-15: FTMO bars + FTMO real swaps (native-swap runs, Model 1);  (2) same EA on FTMO REAL TICKS 2026-09-22 -> 12-19 (BTC 10-30 ->), from AB.json;
(3) guarded FTMO 1-Step $100k path from 2026-01-01 (NAT_FS_* streams = FTMO prices + real swaps, weekend flat), per EA inside the account (taken / blocked / $), monthly, payouts;
    guard OFF path for comparison. -> EA2026.json"""
import importlib.util, json, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); BPS = H.parent / 'Best Profile Search 2026-12-25'
import compare as CP
AB = json.loads((H / 'AB.json').read_text())['A']; ENTS = {e['key']: e for e in CP.RN.entries()}
EA2KEY = {'gold-breakout-ql-a': 'gold-breakout-ql', 'twin-mom': 'morning-momentum', 'viewer-ndq-nx': 'nasdaq-efficiency-breakout', 'donchian-scalper-xau': 'donchian-scalper',
          'btc-gold-breakout-ql': 'btc-gold-breakout'}
CUR = ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'us100-selective-orb-v3', 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb',
       'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout', 'donchian-scalper', 'range-breakout-gold']
STD = [k for k in CUR if k != 'nasdaq-5m-candle-momentum'] + ['nq-box-b2', 'btc-gold-breakout']
a26, b26 = CP.ep('2026-01-01'), CP.ep('2026-12-15'); OUT = {}
alone = {}
for k in sorted(set(CUR) | set(STD)):
    r = [t for t in CP.rows(f'../native-swap/{k}', ENTS[k]['canonical']) if a26 <= t['op'] < b26]; st = CP.stats(r, a26, b26)
    if r: st.update(best_trade_R=round(max(t['R'] for t in r), 2), worst_trade_R=round(min(t['R'] for t in r), 2))
    mon = defaultdict(float)
    for t in r: mon[datetime.fromtimestamp(t['op'], timezone.utc).month] += t['R']
    st['months_R'] = {m: round(v, 1) for m, v in sorted(mon.items())}; st['positive_months'] = sum(v > 0 for v in mon.values())
    a = AB.get(k, {}); alone[k] = dict(name=CP.NAMES[k], symbol=ENTS[k]['canonical'], bars_2026_ftmo_swaps=st, real_ticks_sep_dec=a.get('M4_real_ticks'), bars_sep_dec=a.get('M1_bars'),
                                       ticks_vs_bars_per_trade=a.get('matched_R_diff_per_trade'))
    print(k, st.get('trades'), st.get('R'), st.get('PF'), (a.get('M4_real_ticks') or {}).get('R'), flush=True)
OUT['each EA alone'] = alone

s = importlib.util.spec_from_file_location('simv', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM); SIM.S = H
SIM.PATCH = SIM.PATCH + [
    ("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
     "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; TR.append(dict(t=t, net=net, risk=p['risk'], ea=p['ea'], id=x['id'], bal=bal, phase=PHASE));"),
    ("ent += 1; last = t; GBNOTE(t, c)", "ent += 1; last = t; GBNOTE(t, c); ENT.append(c['id'])")]
SIZE, FEE, DAY = 100000, 463, 86400
for prof, roster in (('Current 12', CUR), ('Steady 12', STD)):
    stream = 'NAT_FS_CUR' if prof == 'Current 12' else 'NAT_FS_STD'; F = SIM.setup(stream, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    END = FP.pts(date(2026, 12, 15)); CAND = [c for c in json.loads((H / f'INPUTS-{stream}.json').read_text())['candidates'] if a26 <= c['op'] < b26]
    for g in (True, False):
        FP.TR, FP.ENT = [], []; ev = []; pays = []; t = FP.pts(date(2026, 1, 1)); n = 0
        while t < END:
            n += 1; FP.PHASE = f'challenge {n}'; ch = FP.phase(SIZE, g, t, False, END)
            if ch['status'] != 'passed':
                d = FP.pday(ch['t']) if ch.get('t') else None; ev.append(dict(date=str(d), event=f'challenge {n} ' + ('FAILED' if ch['status'] == 'breach' else 'still running'), why=ch.get('kind')))
                if ch['status'] != 'breach': break
                t = FP.pts(d + timedelta(days=1)); continue
            pd_ = FP.pday(ch['t']); ev.append(dict(date=str(pd_), event=f'challenge {n} PASSED in {(pd_ - FP.pday(t)).days + 1} days'))
            tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; FP.PHASE = f'funded {n}'; fu = FP.phase(SIZE, g, tf, True, END); ev.append(dict(date=str(FP.pday(tf)), event=f'funded {n} starts ($100k)'))
            for tt, p in FP.PAYS: pays.append(dict(date=str(FP.pday(tt)), payout=round(p))); ev.append(dict(date=str(FP.pday(tt)), event=f'payout ${round(p):,}'))
            if fu['status'] != 'breach': ev.append(dict(date='2026-12-15', event=f'funded {n} alive at data end')); break
            ev.append(dict(date=str(FP.pday(fu['t'])), event=f'funded {n} LOST', why=fu.get('kind'))); t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
        ev.sort(key=lambda e: e['date']); TR = FP.TR; taken = set(FP.ENT)
        per = {}
        for k in roster:
            mine = [x for x in TR if EA2KEY.get(x['ea'], x['ea']) == k]; sig = [c for c in CAND if EA2KEY.get(c['ea'], c['ea']) == k]
            w = [x['net'] for x in mine if x['net'] > 0]; l = [x['net'] for x in mine if x['net'] < 0]
            per[k] = dict(name=CP.NAMES[k], signals_2026=len(sig), taken=len(mine), not_taken=len(sig) - sum(c['id'] in taken for c in sig), pnl_usd=round(sum(x['net'] for x in mine)),
                          R=round(sum(x['net'] / x['risk'] for x in mine if x['risk']), 1), win_pct=round(100 * len(w) / len(mine), 1) if mine else None, PF=round(sum(w) / -sum(l), 2) if l else None)
        mon = defaultdict(lambda: [0, 0.0])
        for x in TR: m = datetime.fromtimestamp(x['t'], timezone.utc).strftime('%Y-%m'); mon[m][0] += 1; mon[m][1] += x['net']
        payd = defaultdict(float)
        for p in pays: payd[p['date'][:7]] += p['payout']
        w = [x['net'] for x in TR if x['net'] > 0]; l = [x['net'] for x in TR if x['net'] < 0]; paid = sum(p['payout'] for p in pays)
        OUT[f"{prof} | guard {'ON' if g else 'OFF'}"] = dict(challenges_bought=n, fees=n * FEE, payouts=pays, paid=paid, net=paid - n * FEE, events=ev,
            trades=len(TR), per_month=round(len(TR) / 11.5, 1), win_pct=round(100 * len(w) / len(TR), 1), PF=round(sum(w) / -sum(l), 2), R=round(sum(x['net'] / x['risk'] for x in TR if x['risk']), 1),
            months=[dict(month=m, trades=v[0], pnl_usd=round(v[1]), payouts_usd=round(payd.get(m, 0))) for m, v in sorted(mon.items())], per_ea=per)
        o = OUT[f"{prof} | guard {'ON' if g else 'OFF'}"]; print(prof, g, n, paid, o['net'], o['trades'], o['PF'], o['R'], flush=True)
(H / 'EA2026.json').write_text(json.dumps(OUT, indent=1)); print('saved')
