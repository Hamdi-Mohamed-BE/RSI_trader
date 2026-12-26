"""2026-12-20 owner: "all should use clear comments ... the current EAs comments should be improved to be clear to me".
Order comments are presentation only: no Best 1-Step strategy reads its own trade comments (checked 2026-12-20: the only comment reads are the guard's
withdrawal-deal check, DEAL_COMMENT on balance deals, and the ORB comment helper says "never use these strings for ownership, sizing or signals").

How: every wrapper gets `#define CALYX_COMMENT_LABEL "<clear name>"` + `#include "CalyxComment.mqh"` right after `#property strict`, and the two send
functions every order passes through call CalyxApplyComment(request) first:
  - guarded:  FTMOOrderSend (CalyxFTMOGuard.mqh copy in the build folder)
  - no guard: CalyxNoOppOrderSend (CalyxNoOpposite.mqh copy in the build folder)
CalyxApplyComment sets the comment only on new orders / market deals (TRADE_ACTION_DEAL, TRADE_ACTION_PENDING), never on SL/TP moves, modifies or removals,
and only when the label is not empty. Only the build-folder COPIES are patched (originals in ../Calyx No Opposite and the shared guard stay byte-identical,
so other profiles are unaffected). Hooked from build.py: compile = CC.hook(compile)."""
import re
from pathlib import Path

LABELS = {   # MT5 comment limit 31 characters
    'nasdaq-5m-candle-momentum': 'Nasdaq 5M Momentum',
    'usdjpy-london-open-momentum': 'USDJPY London Momentum',
    '3-way-gold': 'Gold 3-Way Breakout',
    'ema3': 'Gold EMA3 Trend',
    'us100-selective-orb-v3': 'Nasdaq ORB Selective',
    'xau-rsi-vwap': 'Gold RSI VWAP',
    'orb-volume-profile-volume-confirmed': 'Gold ORB Volume',
    'overnight-bias-orb': 'Nasdaq Overnight Bias ORB',
    'gold-breakout-ql': 'Gold Channel Breakout',
    'morning-momentum': 'Nasdaq Morning Momentum',
    'usdjpy-gotobi': 'USDJPY Gotobi Day',
    'nasdaq-efficiency-breakout': 'Nasdaq Efficiency Breakout',
    'relative-strength': 'Nasdaq Relative Strength',
    'donchian-scalper': 'Gold Donchian Scalper',
    'range-breakout-gold': 'Gold Range Breakout',
    'noise-band-nasdaq': 'Nasdaq Noise Band',
    'uk100-monday-dip': 'UK100 Monday Dip',
    'asia-breakout': 'Gold Asia Breakout',
    'usdjpy-range-merged': '',   # the merged USDJPY EA writes its own per-slot comments (USDJPY Breakout NYC / USDJPY Breakout Daily)
}
assert all(len(v) <= 31 for v in LABELS.values())
MARK = '// CalyxComment 2026-12-20'
HEADER = ('#ifndef CALYX_COMMENT_MQH\n#define CALYX_COMMENT_MQH\n' + MARK + ': clear order comments (Best 1-Step/clear_comments.py). Presentation only.\n'
          '#ifndef CALYX_COMMENT_LABEL\n#define CALYX_COMMENT_LABEL ""\n#endif\n'
          'void CalyxApplyComment(MqlTradeRequest &r)\n  {\n'
          '   if(StringLen(CALYX_COMMENT_LABEL)==0) return;\n'
          '   if(r.action!=TRADE_ACTION_DEAL && r.action!=TRADE_ACTION_PENDING) return;   // entries, pending orders and EA closes; never SL/TP moves or removals\n'
          '   r.comment=StringSubstr(CALYX_COMMENT_LABEL,0,31);\n  }\n#endif\n')
GUARD_OLD = 'bool FTMOOrderSend(const MqlTradeRequest &request,MqlTradeResult &result) {\n   MqlTradeRequest r=request;\n'
GUARD_NEW = GUARD_OLD + '   CalyxApplyComment(r);   ' + MARK + '\n'
CNO_OLD = 'bool CalyxNoOppOrderSend(const MqlTradeRequest &request,MqlTradeResult &result,const bool async=false)\n  {\n'
CNO_NEW = ('bool CalyxNoOppOrderSend(const MqlTradeRequest &request_in,MqlTradeResult &result,const bool async=false)\n  {\n'
           '   MqlTradeRequest request=request_in; CalyxApplyComment(request);   ' + MARK + '\n')


def slug_of(path):
    stem = Path(path).stem
    for s in sorted(LABELS, key=len, reverse=True):
        if stem.endswith(s): return s
    return None


def _patch(p, old, new):
    if not p.exists(): return
    t = p.read_text(encoding='utf-8-sig')
    if MARK in t: return
    assert t.count(old) == 1, (p, old[:50]); p.write_text(t.replace(old, new), encoding='utf-8')


def prepare(mq5):
    """Before compiling one wrapper: label define + include in the wrapper, patched send functions in the folder copies."""
    mq5 = Path(mq5); slug = slug_of(mq5)
    if slug is None: return None
    folder = mq5.parent; (folder / 'CalyxComment.mqh').write_text(HEADER, encoding='utf-8')
    t = mq5.read_text(encoding='utf-8-sig')
    if MARK not in t:
        label = LABELS[slug].replace('"', ''); add = f'#define CALYX_COMMENT_LABEL "{label}"   {MARK}\n#include "CalyxComment.mqh"\n'
        head = '#property strict\n'
        t = head + add + t[len(head):] if t.startswith(head) else add + t
        mq5.write_text(t, encoding='utf-8')
    _patch(folder / 'CalyxFTMOGuard.mqh', GUARD_OLD, GUARD_NEW)
    if folder.name == 'package': _patch(folder.parent / 'CalyxFTMOGuard.mqh', GUARD_OLD, GUARD_NEW)   # guarded: keep the reference copy (PACKAGE.json guard_sha) equal
    _patch(folder / 'CalyxNoOpposite.mqh', CNO_OLD, CNO_NEW)
    return slug


def hook(compile_fn):
    def wrapped(path, *a, **k):
        prepare(path); return compile_fn(path, *a, **k)
    wrapped.__wrapped__ = compile_fn; return wrapped


def check(folder):
    """After a build: every wrapper with a non-empty label carries it, and the send functions call CalyxApplyComment."""
    bad = []
    for p in Path(folder).rglob('*.mq5'):
        s = slug_of(p)
        if s and LABELS[s] and f'#define CALYX_COMMENT_LABEL "{LABELS[s]}"' not in p.read_text(encoding='utf-8-sig'): bad.append(str(p))
    for p in list(Path(folder).rglob('CalyxFTMOGuard.mqh')) + list(Path(folder).rglob('CalyxNoOpposite.mqh')):
        if 'CalyxApplyComment(' not in p.read_text(encoding='utf-8-sig'): bad.append(str(p))
    return bad
