"""Owner 2026-12-10: "can you build profile with them?? the best in your pov?"  ->  pick the best subset of the 31 Good-health EAs.

RULE (frozen before any result was looked at, same idea as Core 8 on 2026-11-05):
  periods from data_split logic, study end 2026-11-28 (exclusive):  dev 2021-12-09 -> 2023-11-28, val 2023-11-28 -> 2024-11-28, OOS 2024-11-28 -> 2026-11-28
  keep an EA if in EACH period: total R > 0, PF >= 1.15 and >= 10 trades.
  Then FTMO sims (frozen sim.py copy = FTMO Good Health 2026-12-09 engine, closed trades, no guard) at 0.25 / 0.4 / 0.5 / 0.75 / 1% vs GOOD (all 31) and B1S.
CAVEAT: the 31 were themselves chosen by recent health (hindsight on the last 10-100 trades) and OOS has been viewed before; this is in-sample selection.
Run: python pick.py  ->  INPUTS_PICK.json, PICK.json; then VARIANT=_PICK python sim.py days && VARIANT=_PICK python sim.py run"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path

H = Path(__file__).resolve().parent; SRC = H.parent / 'FTMO Good Health 2026-12-09'
spec = importlib.util.spec_from_file_location('mi', SRC / 'make_inputs.py'); mi = importlib.util.module_from_spec(spec); spec.loader.exec_module(mi)
mi.H = H   # write INPUTS_PICK.json here
CUTS = [('dev', '2021-12-09', '2023-11-28'), ('val', '2023-11-28', '2024-11-28'), ('oos', '2024-11-28', '2026-11-28')]


def ep(s): return datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()


def stats(rs):
    w = sum(r for r in rs if r > 0); l = -sum(r for r in rs if r < 0)
    return dict(n=len(rs), r=round(sum(rs), 2), pf=round(w / l, 2) if l else 99.0)


def main():
    good = json.loads((SRC / 'MEMBERS.json').read_text(encoding='utf-8'))['good']; board = {k: v['status'] for k, v in good.items()}
    inp = json.loads((SRC / 'INPUTS_GOOD.json').read_text(encoding='utf-8'))['candidates']; out = {}
    for slug in good:
        row = {}
        for name, a, b in CUTS:
            row[name] = stats([c['unit_gross'] for c in inp if c['ea'] == slug and ep(a) <= c['cl'] < ep(b)])
        row['keep'] = all(row[p]['r'] > 0 and row[p]['pf'] >= 1.15 and row[p]['n'] >= 10 for p, _, _ in CUTS)
        out[slug] = row
    keep = [s for s, r in out.items() if r['keep']]
    for s, r in sorted(out.items(), key=lambda x: (not x[1]['keep'], x[0])):
        print(('KEEP ' if r['keep'] else 'drop ') + s.ljust(38), *(f"{p}: n{r[p]['n']:>4} {r[p]['r']:>7.1f}R PF{r[p]['pf']:>5.2f}" for p, _, _ in CUTS))
    mi.build('PICK', keep, board)
    (H / 'PICK.json').write_text(json.dumps(dict(rule=__doc__.split('RULE')[1].split('CAVEAT')[0].strip(), keep=keep, per_ea=out), indent=1), encoding='utf-8')
    print(len(keep), 'kept')


if __name__ == '__main__':
    main()
