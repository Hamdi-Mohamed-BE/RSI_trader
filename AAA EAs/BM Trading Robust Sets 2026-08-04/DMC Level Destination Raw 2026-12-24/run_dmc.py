"""Owner 2026-12-24: "also try it as filter for the dmc we have". The 3 DMC EAs of the Full EA installer (FULL_ITEMS.json effective inputs, risk 1%, adaptive governor off),
UNCHANGED, native MT5 Model 1 on USTEC.exm1 / XAUUSD.exm1 (24 h Exness bars; Christmas session problem), $10k, 2020-01-01 -> 2026-12-19. filter.py then applies the level ranking.
Run from AAA EAs/EA store: uv run python "<this>" """
import importlib.util, json, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
TF = {1: 'M1', 5: 'M5', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}; RISK_KEYS = ('InpRiskPercent', 'InpPortfolioPercent', 'RiskPercent')
sys.argv = ['x', 'native', 'MAIN', 'USTEC.exm1', 'nobh']
s = importlib.util.spec_from_file_location('dl', H / 'study.py'); DL = importlib.util.module_from_spec(s); s.loader.exec_module(DL)
SYM = {'XAUUSD': 'XAUUSD.exm1', 'USTEC': 'USTEC.exm1', 'US100': 'USTEC.exm1'}


def main():
    b = DL.harness(); b.OUT = H / 'native-dmc'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxDMCF'; dest.mkdir(parents=True, exist_ok=True); plan = []
    for it in json.loads((B / 'Portfolio October 2026 ATR6 2026-11-03/FULL_ITEMS.json').read_text(encoding='utf-8-sig')):
        if 'DMC' not in it['label']: continue
        slug = ''.join(c if c.isalnum() else '-' for c in it['label'].lower()).strip('-'); inp = {k: str(v) for k, v in it['inputs'].items()}
        for k in RISK_KEYS:
            if k in inp: inp[k] = '1.0'
        inp['InpAdaptivePortfolioControls'] = 'false'; shutil.copy2(it['expert_path'], dest / f'{slug}.ex5'); sym = SYM[it['canonical']]
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'all': '2020.01.01'}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period=TF[int(it['period'])], expert_dir='CalyxDMCF', expert_file=f'{slug}.ex5', controls={}, common_inputs={},
                        variants={slug: {'label': it['label'], 'inputs': inp}})
        try: b.run_case(sym, slug, 'all')
        except SystemExit as x: print('run_case exit', x, flush=True)
        plan.append(dict(slug=slug, label=it['label'], symbol=sym, ex5=it['expert_path'], ex5_sha=b.sha(Path(it['expert_path'])))); print('DONE', slug, flush=True)
    (H / 'DMC_PLAN.json').write_text(json.dumps(plan, indent=1), encoding='utf-8')


if __name__ == '__main__': main()
