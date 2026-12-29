"""Owner 2026-12-29: "what is the best current profile version?" Current 12 variants on FTMO prices (FTMO swaps), FTMO 1-Step $100k, challenge 0.5%, funded 0.5 / 0.4 / 0.3%
(per-trade risk + guard caps scale, steps.py copied from FTMO vs Exness All EAs), every weekday start 2022-01-03 -> 2025-12-15 + paths from 2024 / 2025 / 2026.
CUR_OLD = as built before 2026-12-29 (12 EAs); CUR_NEW = built today (11, NightFollow B in); CUR_CUT = CUR_OLD minus XAU RSI VWAP + US100 Selective ORB V3 (10, no NightFollow). -> STEPS.json"""
import json, sys
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import steps as ST
if __name__ == '__main__':
    d = json.loads((H / 'INPUTS-CUR_OLD.json').read_text()); d['candidates'] = [c for c in d['candidates'] if c['ea'] not in ('xau-rsi-vwap', 'us100-selective-orb-v3')]
    (H / 'INPUTS-CUR_CUT.json').write_text(json.dumps(d), encoding='utf-8')
    P = H / 'STEPS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    ps = (('from2022', date(2022, 1, 3)), ('from2024', date(2024, 1, 1)), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))
    for k in ('CUR_OLD', 'CUR_NEW', 'CUR_CUT'):
        for r in (0.005, 0.004, 0.003): ST.run(f'{k} funded {r * 100:.1f}%', k, r, 8, OUT, date(2022, 1, 3), ps)
    print('DONE')
