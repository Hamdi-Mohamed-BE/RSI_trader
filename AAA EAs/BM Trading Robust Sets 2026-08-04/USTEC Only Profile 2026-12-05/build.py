"""Owner 2026-12-05: "what if we combine all USTEC EAs in one new profile?" Research only, frozen engines, no new backtests.
Lanes (all already weekend / holiday flat where the source study applied it, 1R = each trade's stop, window 2021-10-07 -> 2026-10-06):
  from Best 1-Step as built (INPUTS-NEWNF via the RS study): nasdaq-5m-candle-momentum, overnight-bias-orb, us100-selective-orb-v3, twin-mom
  rel-strength (RS study lane), noise-area (Noise Area study lane, assumed band stop), noise-band-ustec + turnaround-tuesday USTEC (Multi Firm INPUTS_N75_NBTT).
IBS (fails under weekend flat), Vault Break / Nasdaq Overnight / US100 H1 + NY M30 ORBs (failed or not proven) are NOT included.
Variants: U4 = the 4 USTEC EAs already in Best 1-Step; U5 = U4 + Relative Strength; U8 = U5 + Noise Area + Noise Band + Turnaround Tuesday USTEC.
Writes INPUTS-<V>.json here and INPUTS_<V>.json in Multi Firm Funded (no-guard engine)."""
import json, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
src = {'RS': B / 'Best 1-Step Add Relative Strength 2026-12-05/INPUTS-RS.json', 'NA': B / 'Best 1-Step Add Noise Area 2026-12-05/INPUTS-NA.json', 'NBTT': MF / 'INPUTS_N75_NBTT.json'}
D = {k: json.loads(v.read_text(encoding='utf-8')) for k, v in src.items()}
meta = {k: v for k, v in D['RS'].items() if k != 'candidates'}
pick = lambda d, ea, sym='USTEC': [c for c in D[d]['candidates'] if c['ea'] == ea and c['symbol'] == sym]  # noqa: E731
U4 = sum((pick('RS', e) for e in ('nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'us100-selective-orb-v3', 'twin-mom')), [])
U5 = U4 + pick('RS', 'rel-strength')
U8 = U5 + pick('NA', 'noise-area') + pick('NBTT', 'noise-band-ustec') + pick('NBTT', 'turnaround-tuesday')
for c in U8:   # NB / TT lanes (Multi Firm format) lack guard fields: USTEC $1 per point per lot, so the stop price = open -/+ unit_risk
    if 'end_censored' not in c:
        sd = 1 if c['side'] == 'Long' else -1
        c.update(end_censored=c['cl'] is None, source_forced_close_epoch=None, sl=c['open_price'] - sd * c['unit_risk'], tp=None)
for n, c in (('U4', U4), ('U5', U5), ('U8', U8)):
    s = json.dumps(dict(meta, candidates=c), separators=(',', ':')); (H / f'INPUTS-{n}.json').write_text(s, encoding='utf-8'); (MF / f'INPUTS_{n}.json').write_text(s, encoding='utf-8')
    print(n, len(c))
shutil.copy(src['RS'].parent / 'INPUTS-NEWNF.json', H / 'INPUTS-NEWNF.json')
