"""Why QuantLab shows ~+550% (trail, $10k -> $65k) / +740% (close, $84k) for 2019 -> Dec 2026 and we show +291% / +252% at 1%: replay of OUR native R ledgers
(compounding, R x risk % of balance) with (a) higher fixed risk, (b) their adaptive risk f = clip(stop / median stop of the previous 60 trades, 0.5, 2) x base.
Also the 0.5% fixed native ledgers of the QuantLab-rule versions (Nasdaq 5M QuantLab Video 2026-12-24, 2020 ->): VT / VC (8 ATR, EMA120 trail, DI OFF). -> QUANTLAB_GAP.json"""
import importlib.util, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; Q = B / 'Nasdaq 5M QuantLab Video 2026-12-24'
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD)


def led(folder, k):
    BD.H = folder; P = sorted(BD.positions(k), key=lambda p: p['op']); L = []
    for p in P:
        if p['sl'] <= 0: continue
        d = abs(p['fill'] - p['sl']); L.append((p['op'], (p['gross'] + p['com'] + p['swap']) / (d * p['vol']), d))
    return L


def comp(L, r, adaptive=False):
    b = 1.0; peak = 1.0; dd = 0.0; fs = []
    for i, (t, R, d) in enumerate(L):
        f = 1.0
        if adaptive and i >= 60: f = min(2.0, max(0.5, d / float(np.median([x[2] for x in L[i - 60:i]]))))
        fs.append(f); b *= 1 + r * f * R; peak = max(peak, b); dd = max(dd, 1 - b / peak)
    return dict(ret_pct=round((b - 1) * 100), dd_pct=round(dd * 100, 1), mean_f=round(float(np.mean(fs)), 2))


out = {}
for name, folder, k in (('NEW DI ON (ours, 2019-07 ->)', H, 'DION_1PCT'), ('NEW DI OFF (ours, 2019-07 ->)', H, 'DIOFF_1PCT'),
                        ('Video trail VT (8ATR, DI OFF, 2020 ->)', Q, 'VT'), ('Video close VC (2020 ->)', Q, 'VC')):
    L = led(folder, k); R = np.array([x[1] for x in L]); o = dict(trades=len(L), R=round(float(R.sum()), 1), win=round(float((R > 0).mean() * 100), 1), PF=round(float(R[R > 0].sum() / -R[R < 0].sum()), 2))
    for r in (0.01, 0.015, 0.02, 0.025): o[f'fixed {r*100:g}%'] = comp(L, r)
    for r in (0.01, 0.015): o[f'adaptive base {r*100:g}%'] = comp(L, r, True)
    lo, hi = 0.001, 0.06
    for _ in range(40):
        m = (lo + hi) / 2; lo, hi = (m, hi) if comp(L, m)['ret_pct'] < 550 else (lo, m)
    o['fixed risk for +550%'] = dict(risk_pct=round(hi * 100, 2), **comp(L, hi)); out[name] = o; print(name, json.dumps(o))
(H / 'QUANTLAB_GAP.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
