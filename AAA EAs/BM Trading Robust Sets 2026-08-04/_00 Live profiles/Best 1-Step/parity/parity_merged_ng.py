"""2026-12-21: no-guard wrapper of the USDJPY range merged EA (Packages/Best1Step, merged_ng.py live edits) vs the research merged EA (USDJPY Range Breakouts Raw 2026-12-20/EA).
Native Model 4 USDJPY M1, $100k, 2026-06-01 -> 2026-12-15, both slots, 0.25% per slot (wrapper: InpPortfolioPercent 0.5 x InpSlotRiskFactor 0.5; research: InpRiskPercent 0.5 x 0.5).
Compares every deal (time, type, entry/exit, volume, price). Writes PARITY_MERGED_NG.json. Run from AAA EAs/EA store: uv run python "<this>" """
import importlib.util, json, os, re, shutil
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parents[2]; PKG = B / '_00 Live profiles/Packages/Best1Step'; RAW = B / 'USDJPY Range Breakouts Raw 2026-12-20'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native-mergedng'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def deals(folder):   # every deal row (time, deal type, in/out, volume, price) from the native report
    import gzip, html
    b = gzip.open(next(Path(folder).glob('*.htm.gz'))).read(); t = b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8', 'ignore')
    j = t.find('>Deals<'); out = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t[j:], re.S):
        x = [html.unescape(re.sub('<[^>]+>', '', c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        if len(x) == 13 and x[1].isdigit() and x[4] in ('in', 'out'): out.append((x[0], x[3], x[4], x[5], x[6]))
    return out


def main():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB1MergedNG'; dest.mkdir(parents=True, exist_ok=True)
    pk = next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == 'usdjpy-range-merged')
    raw_ex5 = RAW / 'EA/USDJPY Range Merged.ex5'
    runs = {'WRAP': (PKG / pk['expert'], dict(pk['inputs'])), 'RESEARCH': (raw_ex5, dict(InpRiskPercent='0.5', InpSlotRiskFactor='0.5', InpEnableG7='true', InpEnableG8='true', InpServerUtcOffsetHours='0', InpMagic='26122007'))}
    out = {}
    for tag, (ex5, inp) in runs.items():
        final = b.OUT / tag
        if not final.exists():
            fn = tag.lower() + '.ex5'; shutil.copy2(ex5, dest / fn)
            b.CONFIG.update(model=4, end_date='2026.12.15', periods={'p': '2026.06.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                            timeout_seconds=7200, period='M1', expert_dir='CalyxB1MergedNG', expert_file=fn, controls={}, common_inputs={},
                            variants={tag: {'label': tag, 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case('USDJPY', tag, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            src = b.OUT / f'nw-USDJPY-{tag}-p'
            if src.exists(): shutil.move(str(src), str(final))
        out[tag] = deals(final)
    w, r = out['WRAP'], out['RESEARCH']
    res = dict(wrap_deals=len(w), research_deals=len(r), identical=w == r, first_diff=next(([a, b2] for a, b2 in zip(w, r) if a != b2), None),
               wrap_ex5_sha256=__import__('hashlib').sha256((PKG / pk['expert']).read_bytes()).hexdigest())
    (H / 'PARITY_MERGED_NG.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res)[:600])


if __name__ == '__main__': main()
