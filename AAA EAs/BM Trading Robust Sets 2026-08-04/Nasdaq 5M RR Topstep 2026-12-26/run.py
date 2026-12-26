"""Owner 2026-12-26: Nasdaq 5M win rate / PF with fixed targets 0.5 / 0.75 / 1 / 1.5R vs the installed version, then a Topstep sim.
Installed EX5 + package inputs (DI ON, ATR6 stop, EMA120 trail from +0.5R, no TP, holds overnight), only the listed inputs change. Native MT5 Model 1, USTEC.exm1
(24 h custom copy of Exness M1 bars), 2020-01-01 -> 2026-12-19, $100k, 0.5% risk, 150 ms. Same harness as Nasdaq 5M QuantLab Video 2026-12-24/run.py.
TPx = InpUseFixedTarget + InpRewardRisk x, trail OFF (a pure fixed-RR trade). _FLAT = also close at 15:55 NY (Topstep must be flat by 15:10 CT = 16:10 NY).
CUR (installed) is the existing EMA120_S0.5 run of the QuantLab study (same EX5, inputs, symbol, dates)."""
import importlib.util, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('r', B / 'Nasdaq 5M QuantLab Video 2026-12-24/run.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
BASE = dict(InpRequireDIAgreement='true', InpUseATRTrailing='false', InpUseMATrailing='true', InpTrailMAPeriod='120', InpTrailMAMethod='1', InpTrailMAStartR='0.5')
FLAT = dict(InpCloseAtSessionEnd='true', InpCloseHourNY='15', InpCloseMinuteNY='55')
V = {'CUR_FLAT': dict(BASE, **FLAT)}
for rr in ('0.5', '0.75', '1.0', '1.5'):
    tp = dict(BASE, InpUseMATrailing='false', InpUseFixedTarget='true', InpRewardRisk=rr)
    V[f'TP{rr}'] = tp; V[f'TP{rr}_FLAT'] = dict(tp, **FLAT)
if __name__ == '__main__':
    R.H = H; R.V.clear(); R.V.update(V); R.main(sys.argv[1:])
