"""Owner 2026-12-29: "once we update all rules show its ftmo sim again with new changes and make sure they are correct". Steady 12 as built and pushed (old Steady + Nasdaq 5M, 14 charts,
INPUTS-STD_OLD_NAS.json, FTMO prices + FTMO swaps). Guard model = installed rules of the one-click BATs (NEW_US2: 0.5% of the balance, total open risk 2.5%, US100 2% / other symbols
1.5%, shrink-to-fit, daily latch 2.5%, best-day stop 4.9%, 7 entries / 3 losers a day, floor buffer OFF, Gold Breakout pending pairs reserved, weekend / holiday flat in the stream).
Not modelled: news guard +-2 min (funded), minimum-lot 1.5x rule (no effect at $100k). A) $100k, every weekday start 2022-01-03 -> 2025-12-15 (challenge, then funded 3 y, payout every
30 d); B) single paths from 2022 / 2025 / 2026; C) your live account: $10k size, balance 9,856.12, highest EOD 10,000, start 2026-12-30. -> FINAL.json, FINAL.png"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sims as SI
import importlib.util
S0 = H.parent / 'Best Profile Search 2026-12-25'; s = importlib.util.spec_from_file_location('fn0', S0 / 'fromnow.py'); FN = importlib.util.module_from_spec(s); sys.path.insert(0, str(S0)); s.loader.exec_module(FN)
K = 'STD_OLD_NAS'; DAY = 86400; BAL0 = 9856.12
def finit(stream): FN.RC.S = H; FN._init(stream)
def fone(a):
    d, trail = a; FP = FN._F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = FN._F.VARS['NEW_US2']; FP.TRAIL = trail; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(10000, True, t0, False, t0 + 365 * DAY, bal0=BAL0, hwm0=10000.0); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(10000, True, tf, True, tf + 365 * DAY)
    out.update(fu=fu['status'], pays=[((FP.pday(t) - d).days + 1, p) for t, p in FP.PAYS]); return out
if __name__ == '__main__':
    SM = SI.load('bps_sim0', SI.BPS / 'sim.py'); first = date(2022, 1, 3); OUT = {}
    starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    for guard in (True, False):
        with ProcessPoolExecutor(8, initializer=SI.init, initargs=(K,)) as ex: res = list(ex.map(SI.one, [(d, guard) for d in starts], chunksize=20))
        nm = 'guard' if guard else 'no guard'
        OUT[nm] = dict(history=SM.summ(res), paths={n: SI.path(K, st, guard) for n, st in (('from2022', first), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))})
        g = OUT[nm]['history']['all starts']; print(nm, {k: g.get(k) for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'lost', 'days_median', 'first_payout_day_median', 'first_payout_median',
              'per_month_alive_median', 'funded_lost_12m_pct', 'total_3y_median', 'total_3y_mean')}, {n: (x['challenges'], x['failed'], x['funded_lost'], x['payouts'], x['net']) for n, x in OUT[nm]['paths'].items()}, flush=True)
    MON = date(2026, 12, 30)
    with ProcessPoolExecutor(6, initializer=finit, initargs=(K,)) as ex: fr = list(ex.map(fone, [(d, True) for d in starts], chunksize=20))
    n = len(fr); ps = sorted(x['pass_days'] for x in fr if x['ch'] == 'passed'); p1 = [x['pays'][0] for x in fr if x.get('pays')]
    q = FN.q; OUT['live_10k'] = dict(starts=n, pass_pct=round(100 * len(ps) / n, 1), lost_pct=round(100 * sum(x['ch'] == 'breach' for x in fr) / n, 1),
        pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1), pass_dates=[str(MON + timedelta(days=q(ps, p) - 1)) for p in (.25, .5, .75)],
        payout_dates=[str(MON + timedelta(days=q([x[0] for x in p1], p) - 1)) for p in (.25, .5, .75)], payout_usd=[round(q([x[1] for x in p1], p)) for p in (.25, .5, .75)],
        funded_lost_12m=round(100 * sum(x.get('fu') == 'breach' for x in fr if x['ch'] == 'passed') / max(1, len(ps)), 1),
        payouts_12m_median=round(q([sum(v for _, v in x['pays']) for x in fr if x['ch'] == 'passed'], .5)))
    print('live_10k', OUT['live_10k'], flush=True); (H / 'FINAL.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(19, 6))
    g, ng = OUT['guard']['history']['all starts'], OUT['no guard']['history']['all starts']
    lab = ['Pass <=60 d', 'Pass <=180 d', 'Challenges lost', 'Funded lost 12 m']; x = range(4)
    for k, (h, c) in enumerate(((g, '#c9a227'), (ng, '#9aa6b2'))):
        v = [h['pass_60'], h['pass_180'], h['lost'], h.get('funded_lost_12m_pct') or 0]; ax[0].bar([i + (k - .5) * .38 for i in x], v, .38, color=c, label='guard (installed rules)' if k == 0 else 'no guard')
        for i, vv in zip(x, v): ax[0].text(i + (k - .5) * .38, vv + 1, f'{vv:.1f}%', ha='center', fontsize=8)
    ax[0].set_xticks(list(x)); ax[0].set_xticklabels(lab, fontsize=8.5); ax[0].legend(fontsize=8); ax[0].set_title('Steady 12 (14 charts) FTMO 1-Step $100k, 0.5%: 2022-25 weekday starts', fontsize=9.5); ax[0].grid(alpha=.25, axis='y')
    for k, (nm, c) in enumerate((('guard', '#c9a227'), ('no guard', '#9aa6b2'))):
        P = OUT[nm]['paths']; v = [P[p]['net'] for p in ('from2022', 'from2025', 'from2026')]
        ax[1].bar([i + (k - .5) * .38 for i in range(3)], v, .38, color=c, label=nm)
        for i, p in enumerate(('from2022', 'from2025', 'from2026')): ax[1].text(i + (k - .5) * .38, v[i], f"${v[i]/1000:.0f}k\n{P[p]['challenges']} ch, {P[p]['funded_lost']} lost", ha='center', va='bottom', fontsize=7.5)
    ax[1].set_xticks(range(3)); ax[1].set_xticklabels(['from 2022', 'from 2025', 'from 2026']); ax[1].legend(fontsize=8); ax[1].set_title('One $100k account, net after fees (payout every 30 days)', fontsize=9.5); ax[1].grid(alpha=.25, axis='y'); ax[1].margins(y=.25)
    L = OUT['live_10k']; ax[2].axis('off')
    ax[2].text(0, .95, 'Your account (size $10k, balance $9,856, start 30 Dec 2026)', fontsize=11, weight='bold', va='top')
    rows = [('Chance to pass', f"{L['pass_pct']}% (lost {L['lost_pct']}%)"), ('Pass within 60 / 90 days', f"{L['pass_60']}% / {L['pass_90']}%"),
            ('Pass date (early / typical / late)', ' / '.join(L['pass_dates'])), ('First payout date', ' / '.join(L['payout_dates'])),
            ('First payout amount', ' / '.join(f'${v}' for v in L['payout_usd'])), ('Funded lost within 12 months', f"{L['funded_lost_12m']}%"), ('Payouts first 12 months (median)', f"${L['payouts_12m_median']:,}")]
    for i, (a, b) in enumerate(rows): ax[2].text(0, .82 - i * .1, a, fontsize=9.5); ax[2].text(.5, .82 - i * .1, b, fontsize=9.5, weight='bold')
    fig.tight_layout(); fig.savefig(H / 'FINAL.png', dpi=105); print('DONE')
