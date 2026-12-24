import json, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; W = H.parent / 'Best 1-Step Last Week 2026-12-20/week.py'
src = W.read_text(encoding='utf-8')
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"), ('        if failed: break\n', '')]:
    src = src.replace(a, b)
code = compile(src.split("if __name__ == '__main__':")[0], 'd', 'exec'); NY = ZoneInfo('America/New_York')
for guard in (True, False):
    G = dict(__name__='wk', __file__=str(W)); exec(code, G)
    G['A'] = datetime(2026, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / 'INPUTS-CUR.json'
    r = G['run'](100000.0, guard); A = datetime(2026, 11, 5, tzinfo=NY).timestamp(); Z = A + 86400
    tr = [t for t in r['trades'] if A <= t['op'] < Z]; bl = [b for b in r['blocked'] if A <= b['t'] < Z]
    print('GUARD' if guard else 'NO GUARD', 'day net', round(sum(t['net'] for t in tr)), 'R', round(sum(t['R'] for t in tr), 2))
    for t in tr: print('  ', t['ea'], datetime.fromtimestamp(t['op'], NY).strftime('%H:%M'), round(t['R'], 2), round(t['net']), 'risk', round(t['risk']))
    for b in bl: print('   BLOCKED', b['ea'], datetime.fromtimestamp(b['t'], NY).strftime('%H:%M'), b['why'])
