"""2026-12-24 bug survey: same 2026 FTMO 1-Step path (guarded, 30-day payouts) at the old 2.5% vs the new 2.8% open-risk / daily-reserve limits, CUR and AGG."""
import sys
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; F = B / 'Best 1-Step Last Week 2026-12-20/fullpath.py'
base = F.read_text(encoding='utf-8')
for a, b in [('cycle_ok_from = t0 + 14 * 86400', 'cycle_ok_from = t0 + CYCLE * 86400')]: assert base.count(a) == 1; base = base.replace(a, b)
for name in ('CUR', 'AGG'):
    for lim in ('0.025', '0.028'):
        src = base.replace('0.025 *', lim + ' *'); G = dict(__name__='fp', __file__=str(F)); exec(compile(src.split("if __name__ == '__main__':")[0], 'fp', 'exec'), G)
        G['CYCLE'] = 30; G['SRC'] = H / f'INPUTS-{name}.json'; G['SPEC'].update({'US500': (0.05, 0.01)}); G['load']()
        pts, pday = G['pts'], G['pday']; t = pts(date(2026, 1, 1)); te = pts(G['END']); funded = False; ch = 1; paid = 0.0; n = 0; log = []
        while t < te:
            r = G['phase'](100000, True, t, funded, te); d = pday(r['t']) if r['t'] else None
            if r['status'] == 'open': break
            if funded and r['status'] == 'paid': paid += r['payout']; n += 1; t = r['t']; continue
            if r['status'] == 'passed': log.append(f'pass {d}'); funded = True; t = pts(d + timedelta(days=G['HANDOVER_DAYS'])); continue
            log.append(f"{'funded' if funded else 'challenge'} {r['status']} {d}"); funded = False; ch += 1; t = pts(d + timedelta(days=1))
        print(name, lim, 'challenges', ch, 'payouts', n, 'paid', round(paid), 'net', round(paid - 463 * ch), log, flush=True)
