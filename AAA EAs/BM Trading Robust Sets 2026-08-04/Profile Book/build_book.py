"""Build the profile book PDF from book.json + rules/*.md + the evidence files they point to.

Run:  uv run --with reportlab --with matplotlib --with numpy python build_book.py
(or double-click 'Make Book.bat'). Nothing here touches MT5 or any account.

What it does
- Roster = the profile's PACKAGE.json (the installed EAs). Every EA gets a chapter: its rules page (rules/<slug>.md),
  the inputs it is installed with (read from the package .set + the strategy source, enum codes decoded), its
  5-year results split dev / validation / out-of-sample / last 12 months, per-year R, an equity chart, a three-way
  Monte Carlo, and how it would do alone on an FTMO account.
- Rule check: every [InpName=value] written in a rules page is compared with the installed .set. A mismatch is printed
  in red in the PDF and listed in out/CHECKS.json, so the text cannot silently drift from what the EA trades.
- Profile chapters: how the EAs work together, the guard, guarded challenge / funded results, no-guard results,
  the FTMO-price two-month replay, correlation, contribution of each EA.
"""
import datetime as dt
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

HERE = Path(__file__).resolve().parent
BASE = HERE.parent                                   # BM Trading Robust Sets 2026-08-04
sys.path.insert(0, str(HERE / 'lib'))
sys.path.insert(0, str(BASE.parent / 'Calyx Research Pipeline'))
from eainputs import ea_inputs, read_set              # noqa: E402
import robustness                                      # noqa: E402

CFG = json.loads((HERE / 'book.json').read_text(encoding='utf-8'))
OUT = BASE / CFG['out_dir']; CH = OUT / 'charts'; CH.mkdir(parents=True, exist_ok=True)
CHECKS = []

# ----------------------------------------------------------------------------------------------- fonts / styles
F = 'C:/Windows/Fonts/'
for name, fn in (('Body', 'segoeui.ttf'), ('Body-Bold', 'seguisb.ttf'), ('Body-Italic', 'segoeuii.ttf'), ('Display', 'bahnschrift.ttf'), ('Consolas', 'consola.ttf')):
    pdfmetrics.registerFont(TTFont(name, F + fn))
from reportlab.lib.fonts import addMapping   # noqa: E402
addMapping('Body', 0, 0, 'Body'); addMapping('Body', 1, 0, 'Body-Bold'); addMapping('Body', 0, 1, 'Body-Italic'); addMapping('Body', 1, 1, 'Body-Bold')
# Calyx website palette (static/site.css): night #07100f, panel #0b1715, mint #7ef7c7, lime #c4ff63, muted #789089
NIGHT, PANEL, MINT, LIME = colors.HexColor('#07100f'), colors.HexColor('#0b1715'), colors.HexColor('#7ef7c7'), colors.HexColor('#c4ff63')
INK, MUTED, ACCENT, RED, GREEN = colors.HexColor('#0b1715'), colors.HexColor('#5f7a73'), colors.HexColor('#0b8a63'), colors.HexColor('#b4232a'), colors.HexColor('#0b8a63')
LINE, ZEBRA, SOFT = colors.HexColor('#d6e5e0'), colors.HexColor('#f2f9f6'), colors.HexColor('#e7f6f0')
S = dict(
    title=ParagraphStyle('t', fontName='Display', fontSize=30, leading=34, textColor=colors.white, spaceAfter=8),
    kicker=ParagraphStyle('k', fontName='Consolas', fontSize=8.5, leading=11, textColor=MINT, spaceAfter=6),
    lead=ParagraphStyle('l', fontName='Body', fontSize=11, leading=15.5, textColor=colors.HexColor('#b5c6c1'), spaceAfter=8),
    coversmall=ParagraphStyle('cs', fontName='Body', fontSize=8, leading=11, textColor=colors.HexColor('#91aaa4'), spaceAfter=4),
    h1=ParagraphStyle('h1', fontName='Display', fontSize=19, leading=23, textColor=INK, spaceBefore=2, spaceAfter=3),
    sub=ParagraphStyle('sub', fontName='Body', fontSize=9, leading=12, textColor=MUTED, spaceAfter=8),
    h2=ParagraphStyle('h2', fontName='Body-Bold', fontSize=11, leading=14, textColor=ACCENT, spaceBefore=9, spaceAfter=3),
    body=ParagraphStyle('b', fontName='Body', fontSize=9, leading=12.5, textColor=INK, alignment=TA_LEFT, spaceAfter=3),
    li=ParagraphStyle('li', fontName='Body', fontSize=9, leading=12.5, textColor=INK, leftIndent=14, firstLineIndent=-10, spaceAfter=2),
    small=ParagraphStyle('s', fontName='Body', fontSize=7.5, leading=9.8, textColor=MUTED, spaceAfter=3),
    cell=ParagraphStyle('c', fontName='Body', fontSize=7.3, leading=9, textColor=INK),
    cellb=ParagraphStyle('cb', fontName='Body-Bold', fontSize=7.3, leading=9, textColor=INK),
    cellh=ParagraphStyle('ch', fontName='Body-Bold', fontSize=7.1, leading=8.8, textColor=MINT),
    warn=ParagraphStyle('w', fontName='Body-Bold', fontSize=9, leading=12, textColor=RED, spaceAfter=4),
    badge=ParagraphStyle('bd', fontName='Consolas', fontSize=7.5, leading=10, textColor=ACCENT, spaceAfter=2),
)


def esc(t: str) -> str:
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def inline(t: str) -> str:
    t = esc(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'`([^`]+)`', r'<font face="Consolas" size="8">\1</font>', t)
    t = re.sub(r'\[(Inp[^\]]+)\]', r'<font face="Consolas" color="#5f7a73" size="7">[\1]</font>', t)
    return t


def P(t, st='body'):
    return Paragraph(inline(t) if st not in ('cell', 'cellb') else esc(t), S[st])


def table(rows, widths=None, head=1, zebra=True, font=7.3, bold_first_col=False):
    data = [[Paragraph(esc(c) if not isinstance(c, Paragraph) else c.text, S['cellh'] if i < head else S['cellb'] if (bold_first_col and j == 0) else S['cell'])
             if not isinstance(c, Paragraph) else c for j, c in enumerate(r)] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=head)
    st = [('LINEBELOW', (0, head), (-1, -1), 0.3, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
          ('BACKGROUND', (0, 0), (-1, head - 1), PANEL), ('LINEBELOW', (0, head - 1), (-1, head - 1), 1.2, MINT),
          ('TOPPADDING', (0, 0), (-1, -1), 2.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2), ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    if zebra:
        for i in range(head, len(rows)):
            if (i - head) % 2: st.append(('BACKGROUND', (0, i), (-1, i), ZEBRA))
    t.setStyle(TableStyle(st)); return t


def md_flow(path: Path, setvals: dict | None = None, name: str = ''):
    """Tiny markdown renderer: # title, first line under it = subtitle, ## heading, 1. / - lists, paragraphs."""
    lines = path.read_text(encoding='utf-8').splitlines(); out = []; after_title = False
    warn = []
    if setvals is not None:
        check_rules(path, lines, setvals, name, warn)
    for ln in lines:
        s = ln.rstrip()
        if not s: continue
        if s.startswith('# '): out.append(P(s[2:], 'h1')); out += warn; after_title = True; continue
        if after_title and not s.startswith('#'):
            out.append(P(s, 'sub')); after_title = False; continue
        after_title = False
        if s.startswith('## '): out.append(P(s[3:], 'h2')); continue
        m = re.match(r'^(\d+)\.\s+(.*)', s)
        if m: out.append(Paragraph(f'{m.group(1)}.&nbsp;&nbsp;' + inline(m.group(2)), S['li'])); continue
        if s.startswith('- '): out.append(Paragraph('•&nbsp;&nbsp;' + inline(s[2:]), S['li'])); continue
        out.append(P(s))
    return out


def _val_ok(written: str, installed: str, shown: str) -> bool:
    w = written.strip().split()[0].strip().rstrip('.').lower()
    cands = {installed.strip().lower()} | {x.lower() for x in re.findall(r'[\w.-]+', shown or '')}
    if re.fullmatch(r'-?\d+(\.\d+)?', w):
        return any(abs(float(w) - float(c)) < 1e-9 for c in cands if re.fullmatch(r'-?\d+(\.\d+)?', c))
    return w in cands or any(w in c for c in cands)


def check_rules(path, lines, setvals, name, out):
    text = '\n'.join(lines); bad = []; n = 0
    for grp in re.findall(r'\[(Inp[^\]]+)\]', text):
        for part in grp.split(','):
            m = re.match(r'\s*(Inp\w+)\s*=\s*(.+)', part)
            if not m: continue
            n += 1; k, w = m.group(1), m.group(2)
            if k not in setvals:
                bad.append(f'{k}: not an input of this EA'); continue
            inst, shown = setvals[k]
            if not _val_ok(w, inst, shown): bad.append(f'{k}: page says {w.strip()}, installed {shown}')
    CHECKS.append(dict(ea=name, rules=path.name, input_refs=n, mismatches=bad))
    if bad:
        out.append(P('RULE CHECK FAILED - the page does not match the installed SET: ' + '; '.join(bad), 'warn'))


# ----------------------------------------------------------------------------------------------- stream statistics
def utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)


def ep(d):
    return dt.datetime.strptime(d, '%Y-%m-%d').replace(tzinfo=dt.timezone.utc).timestamp()


SPL = CFG['split']
SPAN = SPL.get('label', '5 years')   # 2026-12-15: 'since 2019'
DSTART = {k: ep(v) for k, v in CFG.get('data_start', {}).items()}   # symbol -> first day of price history
WIN = [('All (' + SPAN + ')', ep(SPL['start']), ep(SPL['end'])), ('Dev (in-sample)', ep(SPL['start']), ep(SPL['dev_end'])),
       ('Validation', ep(SPL['dev_end']), ep(SPL['val_end'])), ('Out-of-sample', ep(SPL['val_end']), ep(SPL['end'])),
       ('Last 12 months', ep(SPL['end']) - 365 * 86400, ep(SPL['end']))]


def r_of(c):
    return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def stats(trades, a, b):
    syms = {x['symbol'] for x in trades}
    if len(syms) == 1 and next(iter(syms)) in DSTART: a = max(a, DSTART[next(iter(syms))])   # per-EA rates count from the symbol's first data day
    if b <= a: return dict(n=0, pm=0, pd=0, R=0, PF=None, win=None, aw=None, al=None, dd=0, wd=None)
    t = sorted([x for x in trades if a <= x['op'] < b], key=lambda x: (x['cl'], x['op'])); r = [x['R'] for x in t]
    months = (b - a) / 86400 / 30.4375; wdays = np.busday_count(utc(a).date(), utc(b).date())
    if not t: return dict(n=0, pm=0, pd=0, R=0, PF=None, win=None, aw=None, al=None, dd=0, wd=None)
    wins = [v for v in r if v > 0]; losses = [v for v in r if v <= 0]
    cum = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.concatenate([[0], cum])) - np.concatenate([[0], cum])))
    days = {}
    for x in t: days[x['day']] = days.get(x['day'], 0) + x['R']
    return dict(n=len(t), pm=len(t) / months, pd=len(t) / max(wdays, 1), R=sum(r), PF=(sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
                win=100 * len(wins) / len(t), aw=np.mean(wins) if wins else None, al=np.mean(losses) if losses else None, dd=dd, wd=min(days.values()))


def f(v, d=1, pct=False, sign=False):
    if v is None or (isinstance(v, float) and math.isnan(v)): return '-'
    s = f'{v:+,.{d}f}' if sign else f'{v:,.{d}f}'
    return s + ('%' if pct else '')


def usd(v, d=0):
    if v is None: return '-'
    return ('-$' if v < 0 else '$') + f'{abs(v):,.{d}f}'


def stats_rows(trades):
    rows = [['Window', 'Trades', '/month', '/day', 'R', 'PF', 'Win %', 'Avg win R', 'Avg loss R', 'Closed DD R', 'Worst day R']]
    for name, a, b in WIN:
        s = stats(trades, a, b)
        rows.append([name, f(s['n'], 0), f(s['pm']), f(s['pd'], 2), f(s['R'], 1, sign=True), f(s['PF'], 2), f(s['win']), f(s['aw'], 2), f(s['al'], 2), f(s['dd']), f(s['wd'], 2)])
    return rows


def year_table(trades):
    """Owner 2026-12-15: per-year breakdown for each EA (calendar years by entry time, UTC; first / last year partial)."""
    rows = [['Year', 'Trades', '/month', '/day', 'R', 'PF', 'Win %', 'Avg win R', 'Avg loss R', 'Closed DD R', 'Worst day R']]
    lo, hi = ep(SPL['start']), ep(SPL['end'])
    for y in sorted({utc(x['op']).year for x in trades}):
        a = max(lo, dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp()); b = min(hi, dt.datetime(y + 1, 1, 1, tzinfo=dt.timezone.utc).timestamp()); s_ = stats(trades, a, b)
        part = ' (part)' if (b - a) < 360 * 86400 else ''
        rows.append([str(y) + part, f(s_['n'], 0), f(s_['pm']), f(s_['pd'], 2), f(s_['R'], 1, sign=True), f(s_['PF'], 2), f(s_['win']), f(s_['aw'], 2), f(s_['al'], 2), f(s_['dd']), f(s_['wd'], 2)])
    return rows


def year_rows(trades):
    ys = sorted({utc(x['op']).year for x in trades})
    row_r = ['R']; row_n = ['Trades']
    for y in ys:
        t = [x['R'] for x in trades if utc(x['op']).year == y]
        row_r.append(f(sum(t), 1, sign=True)); row_n.append(str(len(t)))
    return [['Year'] + [str(y) for y in ys], row_r, row_n]


def mc_rows(trades):
    r = [x['R'] for x in sorted(trades, key=lambda x: (x['cl'], x['op']))]
    if len(r) < 10: return None, None
    full = robustness.three_monte_carlo(r)
    per_year = max(1, round(len(r) / ((ep(SPL['end']) - ep(SPL['start'])) / 86400 / 365.25)))
    one = robustness.three_monte_carlo(r, horizon=per_year)
    rows = [['Test (1,000 runs, seed 20261104)', SPAN, '1 year (' + str(per_year) + ' trades)'],
            ['Reshuffle: real closed DD R / shuffle p95 DD R', f"{full['real']['max_drawdown']:.1f} / {full['reshuffle']['max_drawdown']['p95']:.1f}", '-'],
            ['Reshuffle: real DD worse than % of shuffles (> 95 = clumped)', f"{full['reshuffle']['real_drawdown_worse_than_pct']:.0f}%", '-'],
            ['Resample: % of runs that lose (gate <= 5%)', f"{full['resample']['red_pct']:.1f}%", f"{one['resample']['red_pct']:.1f}%"],
            ['Resample: total R p05 / p50 / p95', '{:+.0f} / {:+.0f} / {:+.0f}'.format(*[full['resample']['total'][k] for k in ('p05', 'p50', 'p95')]),
             '{:+.1f} / {:+.1f} / {:+.1f}'.format(*[one['resample']['total'][k] for k in ('p05', 'p50', 'p95')])],
            ['Resample: max DD R p95', f"{full['resample']['max_drawdown']['p95']:.1f}", f"{one['resample']['max_drawdown']['p95']:.1f}"],
            ['Randomize (drop 10% + extra cost 0-0.1R): % lose (gate <= 10%)', f"{full['randomize']['both']['red_pct']:.1f}%", f"{one['randomize']['both']['red_pct']:.1f}%"],
            ['Randomize: cost only / drop only % lose', f"{full['randomize']['cost_only']['red_pct']:.1f}% / {full['randomize']['drop_only']['red_pct']:.1f}%",
             f"{one['randomize']['cost_only']['red_pct']:.1f}% / {one['randomize']['drop_only']['red_pct']:.1f}%"]]
    verdict = ('PASS' if full['resample']['red_pct'] <= 5 and full['randomize']['both']['red_pct'] <= 10 else 'FAIL') + ' (pipeline stage-6 gates on the full sample)'
    return rows, verdict


def equity_chart(trades, path, title, per_ea=None):
    fig, ax = plt.subplots(figsize=(7.2, 2.5), dpi=150)
    for (n, a, b), col in zip(WIN[1:4], ('#eef3f1', '#fbf5df', '#e3f7ee')):
        ax.axvspan(utc(a), utc(b), color=col, lw=0)
        ax.text(utc(a + 86400 * 10), 0.98, n, transform=ax.get_xaxis_transform(), fontsize=6.5, va='top', color='#5f7a73')
    t = sorted(trades, key=lambda x: x['cl']); x = [utc(v['cl']) for v in t]; y = np.cumsum([v['R'] for v in t])
    ax.plot(x, y, color='#0b8a63', lw=1.6); ax.fill_between(x, 0, y, color='#7ef7c7', alpha=0.18, lw=0)
    ax.axhline(0, color='#9ca3af', lw=0.6)
    ax.set_ylabel('Cumulative R', fontsize=7); ax.tick_params(labelsize=6.5); ax.set_title(title, fontsize=8, loc='left')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis='y', color='#dfeae6', lw=0.5)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
    return Image(str(path), width=180 * mm, height=62 * mm)



# ----------------------------------------------------------------------------------------------- 2026-12-14 with / without the guard
def audit2_section():
    path = BASE / CFG.get('audit2_results', '')
    if not CFG.get('audit2_results') or not path.exists(): return []
    R = json.loads(path.read_text(encoding='utf-8')); g, n, g12 = R['A13-guard'], R['A13-noguard'], R['A12-guard']
    out = [P('Previous 13-EA roster: results with and without the guard', 'h1'), P(CFG['audit2_note'], 'sub')]
    m = lambda v: usd(v)  # noqa: E731
    rows = [['', 'With guard (FTMO funded, 13 EAs)', 'No guard (normal account, 13 EAs)', 'With guard, challenge roster (12 EAs)'],
            ['Period', f"{g['start']} to {g['end']} ({g['months']} months)", f"{n['start']} to {n['end']}", f"{g12['start']} to {g12['end']}"],
            ['Trades', f"{g['trades']:,}", f"{n['trades']:,}", f"{g12['trades']:,}"],
            ['Trades / month', f(g['per_month']), f(n['per_month']), f(g12['per_month'])],
            ['Trades / day (weekdays)', f(g['per_day'], 2), f(n['per_day'], 2), f(g12['per_day'], 2)],
            ['Net profit', m(g['net']) + ' (incl. rewards)', m(n['net']), m(g12['net']) + ' (incl. rewards)'],
            ['Rewards withdrawn (before 90% split)', m(g['withdrawn']), 'none (compounding)', m(g12['withdrawn'])],
            ['Profit factor / win rate', f"{f(g['pf'], 2)} / {f(g['win'])}%", f"{f(n['pf'], 2)} / {f(n['win'])}%", f"{f(g12['pf'], 2)} / {f(g12['win'])}%"],
            ['Max closed-balance drawdown', f"{m(g['closed_dd'])} = {f(g['closed_dd_pct'], 2)}% of $100k", f"{m(n['closed_dd'])} = {f(n['closed_dd_pct'], 2)}% of the peak", f"{m(g12['closed_dd'])} = {f(g12['closed_dd_pct'], 2)}% of $100k"],
            ['Max floating-equity drawdown', f"{m(g['float_dd'])} = {f(g['float_dd_pct'], 2)}% of $100k", f"{m(n['float_dd'])} = {f(n['float_dd_pct'], 2)}% of the peak", f"{m(g12['float_dd'])} = {f(g12['float_dd_pct'], 2)}% of $100k"],
            ['Green / red days', f"{g['green_days']} / {g['red_days']}", f"{n['green_days']} / {n['red_days']}", f"{g12['green_days']} / {g12['red_days']}"],
            ['Days the intraday low reached -3% (FTMO daily limit)', str(g['days_below_3pct']), str(n['days_below_3pct']), str(g12['days_below_3pct'])],
            ['FTMO 10% trailing limit touched', ', '.join(e['first'] for e in g['breach_episodes']) or 'never', 'not an FTMO account', ', '.join(e['first'] for e in g12['breach_episodes']) or 'never']]
    out.append(table(rows, [46 * mm, 46 * mm, 44 * mm, 44 * mm], bold_first_col=True))
    out.append(P(CFG['audit2_touch_note'], 'small'))
    for r, key, log in ((g, 'A13-guard', False), (n, 'A13-noguard', True)):
        out.append(PageBreak()); out.append(P(r['label'], 'h2'))
        out.append(Image(str(CH / f'audit2_equity_{key}.png'), width=180 * mm, height=73 * mm))
        dayrows = [['', 'Day', 'Closed P&L', '% of the day-start balance', 'Lowest equity in the day', 'Trades', 'Main EAs that day']]
        for lab, lst, k in (('Best', r['best_closed'], 'closed'), ('Worst', r['worst_closed'], 'closed'), ('Lowest intraday', r['worst_low'], 'low')):
            for i, d in enumerate(lst):
                eas = ', '.join(f"{R['names'].get(e, e)} {usd(v)}" for e, v in d['eas'].items())
                dayrows.append([lab if i == 0 else '', d['day'], usd(d['closed']), f(d['closed_pct'], 2, sign=True) + '%', f(d['low_pct'], 2, sign=True) + '%', str(d['trades']), eas])
        out.append(table(dayrows, [16 * mm, 18 * mm, 18 * mm, 20 * mm, 20 * mm, 11 * mm, 77 * mm], font=6.6))
        yr = [['Year'] + list(r['years'])] + [['Net'] + [usd(v) for v in r['years'].values()]]
        out.append(table(yr, None))
        out.append(PageBreak()); out.append(P(r['label'] + ': equity of every EA', 'h2'))
        out.append(Image(str(CH / f'audit2_per_ea_{key}.png'), width=180 * mm, height=180 * mm * 1.75 * 4 / 7.4))
        er = [['EA', 'Trades', '/month', 'Net', 'Share', 'PF', 'Win %', 'Best day', 'Worst day']]
        for e in r['eas']:
            er.append([R['names'].get(e['ea'], e['ea']), str(e['trades']), f(e['per_month']), usd(e['net']), f(e['share'], 1) + '%', f(e['pf'], 2), f(e['win']), usd(e['best_day']), usd(e['worst_day'])])
        out.append(table(er, [52 * mm, 14 * mm, 13 * mm, 22 * mm, 14 * mm, 12 * mm, 12 * mm, 20 * mm, 20 * mm]))
    sc = R['step_checks']; out.append(PageBreak()); out.append(P('Tester checks of the audit fixes (MT5 strategy tester)', 'h2'))
    out.append(P(CFG['audit2_checks_note'], 'small'))
    cr = [['Check', 'Result', 'What happened']] + [[c['id'], c['result'], c['detail']] for c in sc['guard'] if not c['id'].startswith('setup') and c['id'] not in ('lock-held-by-test', 'forced-failed-entry')]
    out.append(table(cr, [42 * mm, 12 * mm, 126 * mm], font=6.4))
    gb = sc.get('gold_breakout') or {}
    if gb:
        out.append(P('Gold Breakout QL rejected-entry fix (XAUUSD M30, real ticks 2026-09-01 to 2026-12-01, $100k, 0.5%)', 'h2'))
        out.append(table([['Version', 'Trades', 'Net', 'Note']] + [[k, str(v.get('trades')), usd(v.get('net', 0)), v.get('note', '')] for k, v in gb.items() if isinstance(v, dict)], [30 * mm, 16 * mm, 22 * mm, 112 * mm]))
    out.append(PageBreak()); return out

# ----------------------------------------------------------------------------------------------- 2026-12-14/15 versions, Nasdaq DI ON, add-on screen
def update_section():
    path = BASE / CFG.get('update_results', '')
    if not CFG.get('update_results') or not path.exists(): return []
    U = json.loads(path.read_text(encoding='utf-8')); pc = lambda v: '-' if v is None else f(100 * v, 1, True)   # noqa: E731
    out = [P('Earlier selection evidence (2021-2026 data): Nasdaq DI ON, roster cuts and candidate EAs', 'h1'), P(CFG['update_note'], 'sub')]
    out.append(P('Guarded FTMO 1-Step challenge, $100k, 0.5% per trade', 'h2'))
    rows = [['Version', 'EAs', 'Trades', '/month', '/day', 'R 5 y', 'Pass <= 30 / 60 / 90 / 180 d (MC)', 'Lost (MC)', 'Median d', 'History <= 180 d: all / dev / val / OOS']]
    for v in U['versions']:
        c = v['challenge']; m, h = c['mc'], c['hist']
        rows.append([v['label'], str(v['eas']), f"{v['trades']:,}", f(v['trades'] / 60), f(v['trades'] / 1260, 2), f(v['r'], 0, sign=True),
                     ' / '.join(pc(m[k]) for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180')), pc(m['breach']), f(m['median_days'], 0),
                     ' / '.join(pc(h[w]['pass_180']) for w in ('all', 'dev', 'val', 'oos'))])
    out.append(table(rows, [46 * mm, 9 * mm, 12 * mm, 11 * mm, 9 * mm, 11 * mm, 34 * mm, 12 * mm, 11 * mm, 35 * mm], font=6.3, bold_first_col=True))
    ng = [v for v in U['versions'] if v.get('challenge_noguard')]
    if ng:
        out.append(P('Same challenge WITHOUT the guard (FTMO rules only, 0.5% per trade)', 'h2'))
        rows = [['Version', 'Pass <= 30 / 60 / 90 / 180 d (MC)', 'Lost (MC)', 'Median d', 'History <= 180 d / lost', 'With guard: <= 180 d / lost (MC)']]
        for v in ng:
            m, h, gm = v['challenge_noguard']['mc'], v['challenge_noguard']['hist'], v['challenge']['mc']
            rows.append([v['label'], ' / '.join(pc(m[k]) for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180')), pc(m['breach']), f(m['median_days'], 0),
                         pc(h['all']['pass_180']) + ' / ' + pc(h['all']['breach']), pc(gm['pass_180']) + ' / ' + pc(gm['breach'])])
        out.append(table(rows, [52 * mm, 40 * mm, 15 * mm, 15 * mm, 28 * mm, 30 * mm], font=6.5, bold_first_col=True))
    out.append(P('Guarded FTMO 1-Step funded (Ready for FTMO re-run after every reward), Monte Carlo 36 months', 'h2'))
    rows = [['Version', '$/month while alive', '3-year total median / mean', 'Lost by 12 m / 36 m', 'Median life (d)', 'History: lost by 12 m']]
    for v in U['versions']:
        x = v['funded']
        if not x: continue
        m = x['mc']; rows.append([v['label'], usd(m['per_month']), usd(m['total_median']) + ' / ' + usd(m['total_mean']), pc(m['lost_12']) + ' / ' + pc(m['lost_36']),
                                  f(m['median_life'], 0) if m['median_life'] else '> 36 m', pc(x['hist']['lost_12'])])
    out.append(table(rows, [56 * mm, 24 * mm, 36 * mm, 26 * mm, 20 * mm, 22 * mm], font=6.6, bold_first_col=True))
    out.append(P(CFG['update_plus_note'], 'small')); out.append(PageBreak())
    out.append(P('Same 5-year backtest for every version (2021-10-07 to 2026-10-06, $100k, 0.5% of the current balance)', 'h2'))
    out.append(Image(str(CH / 'update_versions_equity.png'), width=180 * mm, height=70 * mm))
    rows = [['Version', 'Guard', 'Trades', '/month', '/day', 'Total made', 'PF', 'Win %', 'Closed / floating DD', 'Best / worst day', 'Days <= -3%', 'First FTMO limit touch']]
    for k, nm in (('CURRENT', 'Current'), ('DION', 'DI ON'), ('N4', 'DI ON + 4'), ('N5V', 'DI ON + 5'), ('N8', 'DI ON + 8')):
        for gk, gl in (('guard', 'yes'), ('noguard', 'no')):
            s = U['curves'][f'{k}-{gk}']; ft = s['first_touch']
            rows.append([nm, gl, f"{s['trades']:,}", f(s['per_month']), f(s['per_day'], 2), usd(s['total']) + (' (incl. rewards)' if gk == 'guard' else ''), f(s['pf'], 2), f(100 * s['win']),
                         f(s['closed_dd'], 1) + '% / ' + f(s['float_dd'], 1) + '%', f(s['best'][0], 2, sign=True) + '% / ' + f(s['worst'][0], 2, sign=True) + '%', str(s['days_3']),
                         (ft[0] + ' (' + ft[1] + ')') if (ft and gk == 'guard') else ('-' if gk == 'guard' else 'n/a')])
    out.append(table(rows, [20 * mm, 9 * mm, 12 * mm, 11 * mm, 9 * mm, 30 * mm, 9 * mm, 10 * mm, 21 * mm, 21 * mm, 11 * mm, 22 * mm], font=6.1, bold_first_col=True))
    out.append(P(CFG['update_curves_note'], 'small')); out.append(PageBreak())
    out.append(P('Every website / research EA added alone to "current minus Selective ORB" (guarded challenge, 0.5%)', 'h2'))
    out.append(P(CFG['update_screen_note'], 'small'))
    rows = [['Version', 'Trades / month (EA)', 'R 5 y (EA)', 'PF (EA)', 'Pass <= 30 / 60 / 90 / 180 d', 'Lost', 'History <= 180 d', 'Change vs base 60 / 180 / lost', 'Passes']]
    srt = sorted(U['screen']['rows'].items(), key=lambda kv: (not kv[0].startswith(('CUR', 'BASE')), -kv[1].get('d180', 99), -kv[1].get('d60', 0)))
    for k, r_ in srt:
        rows.append([k, str(r_.get('per_month', '')), f(r_['r'], 1, sign=True) if 'r' in r_ else '', f(r_['pf'], 2) if 'pf' in r_ else '',
                     ' / '.join(pc(r_[x]) for x in ('p30', 'p60', 'p90', 'p180')), pc(r_['lost']), pc(r_['h180']),
                     (f"{r_['d60']:+.1f} / {r_['d180']:+.1f} / {r_['dlost']:+.1f}") if 'd60' in r_ else '', 'YES' if r_.get('candidate') else ''])
    out.append(table(rows, [44 * mm, 13 * mm, 11 * mm, 10 * mm, 44 * mm, 10 * mm, 13 * mm, 26 * mm, 9 * mm], font=5.7, bold_first_col=True))
    out.append(PageBreak()); c, c8 = U['corr_current'], U['corr_n8']
    out.append(P('Correlation', 'h2')); out.append(P(CFG['update_corr_note'], 'small'))
    rows = [['', '13-EA roster at the time', 'DI ON + 8 (20 EAs, funded roster)'],
            ['Average correlation between two EAs, daily / monthly', f(c['daily'], 3) + ' / ' + f(c['monthly'], 3), f(c8['daily'], 3) + ' / ' + f(c8['monthly'], 3)],
            ['Losing months', pc(c['losing_months']), pc(c8['losing_months'])],
            ['EAs losing together on the 10 worst days (average)', f(c['worst10_losing_eas'], 1) + ' of ' + str(c['eas']), f(c8['worst10_losing_eas'], 1) + ' of ' + str(c8['eas'])]]
    out.append(table(rows, [80 * mm, 45 * mm, 55 * mm], bold_first_col=True))
    rows = [['EA (current profile)', 'Correlation with the rest: daily', 'monthly']] + [[k, f(v[0], 2), f(v[1], 2)] for k, v in sorted(c['vs_rest'].items(), key=lambda kv: -kv[1][1])]
    out.append(table(rows, [80 * mm, 45 * mm, 30 * mm], font=6.8))
    out.append(PageBreak()); return out


# ----------------------------------------------------------------------------------------------- FTMO tables
def single_rows(res_key, res):
    r = res.get(res_key)
    if not r: return None
    rows = [['FTMO 1-Step, alone, risk', 'Funded <= 60 d', '<= 180 d', 'Median days to funded', 'Accounts bought', 'Net $/month median', 'Lose money over 36 m']]
    for k, v in sorted(r['types'].items(), key=lambda kv: float(kv[0].split('@')[1])):
        if not k.startswith('FTMO_1S'): continue
        m = v['mc']
        rows.append([k.split('@')[1] + '%', f(m['funded_within']['60'], 1, True), f(m['funded_within']['180'], 1, True), f(m['first_funded_day_median'], 0),
                     f(m['buys_mean'], 2), usd(m['monthly_median']), f(m['loss_36m'], 1, True)])
    return rows


FUNDED_ONLY = {e['stream_key'] for e in CFG['eas'] if e.get('funded_only')}


def stopout_check(cands):
    """C3 2026-12-11: each EA's median full stop-out (close at the SL) must sit in [-1.05R, -0.98R]. An EA listed in book.json
    'stopout_cost_exceptions' passes only if its GROSS stop-out (before commission / swap) is inside that range."""
    import statistics as _st
    by, gross = {}, {}
    for c in cands:
        if c.get('cl') and c.get('sl') and c.get('close_price') is not None and abs(c['close_price'] - c['sl']) <= 1e-5 * abs(c['sl']):
            by.setdefault(c['ea'], []).append(r_of(c)); gross.setdefault(c['ea'], []).append(c['unit_gross'] / c['unit_risk'])
    exc = CFG.get('stopout_cost_exceptions', {}); bad = []
    for ea, v in sorted(by.items()):
        m = _st.median(v); g = _st.median(gross[ea]); ok = -1.05 <= m <= -0.98 or (ea in exc and -1.05 <= g <= -0.98)
        print(f'stop-out check {ea}: median {m:+.3f}R (gross {g:+.3f}R, n={len(v)}) {"OK" if ok else "FAIL"}', flush=True)
        if not ok: bad.append(ea)
    if bad: raise SystemExit(f'C3 stop-out check FAILED for {bad}: R scale of the stream is wrong; report not built')


def load_stream():
    d = json.loads((BASE / CFG['stream']).read_text())
    stopout_check(d['candidates'])   # C3 (CoTrader audit 2026-12-11): fail the build if any EA's R scale is off
    out = []
    for c in d['candidates']:
        out.append(dict(ea=CFG.get('stream_merge', {}).get(c['ea'], c['ea']), op=c['op'], cl=c['cl'] or c['op'], R=r_of(c), symbol=c['symbol'], side=c['side'],
                        day=utc(c['op']).strftime('%Y-%m-%d')))
    return out


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.exists() else 'MISSING'


# ----------------------------------------------------------------------------------------------- build
def main():
    pkg = json.loads((BASE / CFG['package_json']).read_text(encoding='utf-8')); pdir = BASE / CFG['package_dir']
    eacfg = {e['slug']: e for e in CFG['eas']}
    stream = load_stream(); single = json.loads((BASE / CFG['single_results']).read_text())
    story = []; toc = []

    # ---- cover (dark, Calyx website style; drawn background in cover_bg)
    full = stream; stream = [x for x in full if x['ea'] not in FUNDED_ONLY]
    names = [e['label'] for e in pkg['entries']]
    fo = [e['label'] for e in pkg['entries'] if eacfg.get(e['slug'], {}).get('funded_only')]
    story += [Spacer(1, 62 * mm), P('CALYX RESEARCH · PROFILE REPORT FOR REVIEW', 'kicker'), P(CFG['title'], 'title'),
              P((f"{len(names) - len(fo)} expert advisors in the challenge, {len(names)} once funded, on one MT5 account." if fo else f"{len(names)} expert advisors on one MT5 account, the same in the challenge and once funded.") + " Every rule written as coded, every setting as installed, "
                f"and the evidence behind each one: native MT5 backtests, prop-rule replays and Monte Carlo.", 'lead'), Spacer(1, 4 * mm)]
    total = stats(stream, WIN[0][1], WIN[0][2])
    kp = [['Trades / month', 'Profit factor', 'Total R, ' + SPAN, 'Closed DD R', 'Worst day R'],
          [f(total['pm']), f(total['PF'], 2), f(total['R'], 0, sign=True), f(total['dd']), f(total['wd'], 2)]]
    kt = Table([[Paragraph(c, ParagraphStyle('kh', fontName='Consolas', fontSize=7, leading=9, textColor=colors.HexColor('#91aaa4'))) for c in kp[0]],
                [Paragraph(c, ParagraphStyle('kv', fontName='Display', fontSize=17, leading=20, textColor=MINT)) for c in kp[1]]], colWidths=[36 * mm] * 5)
    kt.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), PANEL), ('LINEABOVE', (0, 0), (-1, 0), 1.5, MINT), ('TOPPADDING', (0, 0), (-1, -1), 5),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 6), ('LEFTPADDING', (0, 0), (-1, -1), 7)]))
    story += [kt, Spacer(1, 5 * mm),
              P(f"Challenge roster: {', '.join(n for n in names if n not in fo)}. Funded only: {', '.join(fo) or '-'}. "
                f"Version {pkg['version']} · {dt.date.today().strftime('%d %B %Y')}.", 'coversmall'),
              P('Research document. Backtest and simulation results are not a forecast. Native MT5, Python replay and Monte Carlo are different kinds of evidence; '
                'each table says which one it is. Nothing in this report was produced by trading a live account.', 'coversmall'), PageBreak()]
    story.append(P('At a glance', 'h1'))
    story.append(P('Challenge roster, all EAs together at 1R per trade (no guard).', 'sub'))
    story.append(table(stats_rows(stream), [30 * mm] + [14.5 * mm] * 10))
    story.append(P(CFG['stream_note'], 'small')); story.append(P(SPL['note'], 'small'))
    story.append(P('The 12 EAs in this version', 'h2'))
    rt = [['#', 'EA', 'Chart', 'Trades', '/month', 'R ' + SPAN, 'PF']]
    for i, e in enumerate(pkg['entries'], 1):
        k = eacfg.get(e['slug'], {}).get('stream_key'); s0 = stats([x for x in full if x['ea'] == k], WIN[0][1], WIN[0][2])
        rt.append([f'3.{i}', e['label'] + (' (new 2026-12-21)' if e['slug'] == 'donchian-scalper' else ''), f"{e['symbol']} {e['timeframe']}", f(s0['n'], 0), f(s0['pm']), f(s0['R'], 1, sign=True), f(s0['PF'], 2)])
    story.append(table(rt, [12 * mm, 70 * mm, 28 * mm, 16 * mm, 16 * mm, 20 * mm, 14 * mm]))
    story.append(P('Contents', 'h2'))
    roster = [P('1. How the profile works together, and the guard', 'li'), P('2. Profile results: combined trades, Monte Carlo, guarded FTMO challenge and funded, pass rate with and without the guard, starting a new FTMO account, live demo check, Relative Strength', 'li'),
              P('3. One chapter per EA (rules as coded, installed inputs, results, Monte Carlo, alone on FTMO):', 'li')]
    for i, e in enumerate(pkg['entries'], 1):
        roster.append(P(f"   3.{i} {e['label']} · {e['symbol']} {e['timeframe']}" + (' · funded only' if eacfg.get(e['slug'], {}).get('funded_only') else ''), 'li'))
    roster.append(P('4. Verification and limitations', 'li')); roster.append(P('5. Questions for the reviewer', 'li')); story += roster; story.append(PageBreak())

    # ---- profile pages
    for p in CFG['profile_pages']:
        story += md_flow(HERE / p); story.append(Spacer(1, 3 * mm))
    story.append(P('Guard settings chosen by the FTMO install', 'h2'))
    story.append(table([['Setting', 'Value']] + [[k, v] for k, v in CFG['ready_for_ftmo_overrides'].items()], [60 * mm, 115 * mm]))
    helpers = read_set(pdir / pkg['entries'][0]['settings'])
    story.append(P('Guard inputs compiled into every EA (defaults before the install applies the choices above):', 'small'))
    hv = [[k, v] for k, v in helpers.items() if k.startswith('FTMO') and not k.startswith('FTMOExpected')]
    story.append(table([['Input', 'SET value']] + hv, [70 * mm, 40 * mm])); story.append(PageBreak())

    # ---- profile results
    story.append(P('2. Profile results (all EAs together)', 'h1'))
    story.append(P('Native MT5 trade ledgers of all EAs combined in time order, at 1R per trade each (no guard). This is the raw edge of the profile before sizing.', 'sub'))
    story.append(table(stats_rows(stream), [30 * mm] + [14.5 * mm] * 10))
    story.append(table(year_rows(stream), None))
    story.append(equity_chart(stream, CH / 'profile.png', 'Profile, cumulative R (all EAs, 1R each)'))
    rows, verdict = mc_rows(stream); story.append(P('Three-way Monte Carlo (profile)', 'h2')); story.append(table(rows, [95 * mm, 40 * mm, 40 * mm])); story.append(P('Verdict: ' + verdict, 'small'))

    # contribution + correlation
    story.append(P('What each EA adds', 'h2'))
    crow = [['EA', 'Trades', '/month', 'R ' + SPAN, 'Share of R', 'R dev', 'R val', 'R OOS', 'R last 12 m', 'PF']]
    for e in pkg['entries']:
        k = eacfg.get(e['slug'], {}).get('stream_key'); t = [x for x in full if x['ea'] == k]
        s = [stats(t, a, b) for _, a, b in WIN]
        crow.append([e['label'] + (' (funded only)' if k in FUNDED_ONLY else ''), f(s[0]['n'], 0), f(s[0]['pm']), f(s[0]['R'], 1, sign=True), f(100 * s[0]['R'] / total['R'], 1, True), f(s[1]['R'], 1, sign=True),
                     f(s[2]['R'], 1, sign=True), f(s[3]['R'], 1, sign=True), f(s[4]['R'], 1, sign=True), f(s[0]['PF'], 2)])
    story.append(table(crow, [44 * mm, 13 * mm, 13 * mm, 15 * mm, 15 * mm, 15 * mm, 15 * mm, 15 * mm, 17 * mm, 11 * mm]))
    story.append(P('Share of R is measured against the challenge roster total; the funded-only EA is shown for comparison.', 'small'))
    story.append(corr_chart(pkg, eacfg, full)); story.append(PageBreak())
    if not CFG.get('current_only'):   # 2026-12-22 owner: only the current roster and 2020 data
        story += audit2_section()
        story += update_section()

    # guarded
    g = CFG['guarded']; story.append(P('Guarded FTMO 1-Step: challenge', 'h1')); story.append(P(g['note'], 'small'))
    ch = json.loads((BASE / g['challenge']).read_text())
    rws = [['Starts', 'Runs', 'Pass <= 30 d', '<= 60 d', '<= 90 d', '<= 180 d', 'Account lost', 'Median days', 'Median trades']]
    for lab, key in (('Monte Carlo', None), ('History: all starts', 'all'), ('History: dev starts', 'dev'), ('History: validation starts', 'val'), ('History: OOS starts', 'oos')):
        m = ch['mc'] if key is None else ch['hist'][key]
        rws.append([lab, f(m['n'], 0)] + [f(100 * m[x], 1, True) for x in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach')] + [f(m['median_days'], 0), f(m['median_trades'], 0)])
    story.append(table(rws, [38 * mm, 14 * mm] + [17 * mm] * 7))
    story.append(P('Guarded FTMO 1-Step: funded', 'h2'))
    fu = json.loads((BASE / g['funded']).read_text())
    rws = [['Starts', 'Runs', 'Horizon', '$/month while alive (median)', 'Total median', 'Total p25 / p75', 'First reward day / $ (median)', 'Account lost by 12 m / end', 'Trades / month']]
    for lab, key in (('Monte Carlo', 'mc'), ('History', 'hist')):
        m = fu[key]
        rws.append([lab, f(m['n'], 0), f(m['horizon_days'] / 30.44, 0) + ' months', '$' + f(m['monthly_income_while_alive_median'], 0), '$' + f(m['income_total_median'], 0),
                    '$' + f(m['income_total_p25'], 0) + ' / $' + f(m['income_total_p75'], 0), f(m['first_payout_day_median'], 0) + ' / $' + f(m['first_payout_median'], 0),
                    f(100 * m['ended_by_12m'], 1, True) + ' / ' + f(100 * m['ends_breach'], 1, True), f(m['trades_per_month_alive_median'], 1)])
    story.append(table(rws, [22 * mm, 12 * mm, 17 * mm, 22 * mm, 20 * mm, 26 * mm, 24 * mm, 24 * mm, 15 * mm]))
    mp = fu.get('mc_payouts')   # 2026-12-22: 30-day payout cycle (owner rule 2026-12-21)
    if mp: story.append(P(f"Rewards every {fu.get('payout_cycle_days', 30)} days (Monte Carlo): {f(100 * mp['paths_with_payout'], 1, True)} of accounts receive at least one reward; "
                          f"first reward on day {f(mp['first_payout_day_median'], 0)} of the funded account (median), median {usd(mp['first_payout_median'])} (mean {usd(mp['first_payout_mean'])}); "
                          f"median {f(mp['payouts_per_path_median'], 0)} rewards per account over 36 months; average reward per 30-day cycle {usd(mp['avg_payout_per_30d_median'])} (median of accounts).", 'body'))
    story.append(P('With floor stop OFF the guard keeps trading down to FTMO\'s floor, so a funded account can be lost (the "lost" column). With floor stop ON the challenge sims showed 0% breaches but more accounts stuck near the floor.', 'small'))
    story += pass_section(g)
    story += fullpath_section()
    story += live_check_section()

    story.append(PageBreak())
    if not CFG.get('current_only'): story += noguard_section()
    story += rs_section(full, g)
    if not CFG.get('current_only'): story += loo_section()

    # live replay
    lr = json.loads((BASE / CFG['live_replay']).read_text()) if not CFG.get('current_only') else {'modes': {}}
    if lr['modes']:
        story.append(P('Previous 13-EA roster: FTMO prices, last two months (guard replay, $10k, 0.5%)', 'h1')); story.append(P(CFG['live_replay_note'], 'small'))
        rws = [['Mode', 'Trades', '/month', '/day', 'Win %', 'RR', 'R', 'Net $', 'PF', 'Max equity DD $', 'Result']]
        for mode, m in lr['modes'].items():
            t = m['total']
            res = ('passed ' + m['passed']) if m.get('passed') else ('breached ' + m['breached']) if m.get('breached') else '-'
            rws.append([mode, f(t['taken'], 0), f(t['taken_per_month']), f(t['taken_per_weekday'], 2), f(t['win_rate']), f(t['RR'], 2), f(t['R'], 1, sign=True), f(t['net'], 0, sign=True),
                        f(t['PF'], 2), f(m['max_equity_dd'], 0), res])
        story.append(table(rws, [22 * mm, 13 * mm, 13 * mm, 12 * mm, 13 * mm, 11 * mm, 14 * mm, 16 * mm, 11 * mm, 20 * mm, 30 * mm]))
        for mode in ('CHALLENGE', 'FUNDED'):
            m = lr['modes'].get(mode)
            if not m: continue
            story.append(P(f'{mode.title()} mode, per EA', 'h2'))
            rws = [['EA', 'Signals', 'Taken', 'Win %', 'RR', 'R', 'Net $', 'Blocked by the guard']]
            for ea, v in m['per_ea'].items():
                rws.append([ea, f(v['signals'], 0), f(v['taken'], 0), f(v['win_rate']), f(v['RR'], 2), f(v['R'], 2, sign=True), f(v['net'], 0, sign=True),
                            '; '.join(f'{k} {n}' for k, n in (v.get('blocked') or {}).items()) or '-'])
            story.append(table(rws, [45 * mm, 13 * mm, 12 * mm, 12 * mm, 10 * mm, 13 * mm, 14 * mm, 61 * mm]))
            story.append(P('Guard blocks (all EAs): ' + '; '.join(f'{k} {n}' for k, n in m['total'].get('blocked', {}).items()), 'small'))
        story.append(PageBreak())

    # ---- EA chapters
    for i, e in enumerate(pkg['entries'], 1):
        c = eacfg.get(e['slug'])
        story.append(P(f"3.{i} {e['label']}", 'h1'))
        story.append(P(f"{e['symbol']} · {e['timeframe']} chart · magic {e['magic']} · build fingerprint {e['expert_sha'][:12]} / settings {e['settings_sha'][:12]}", 'sub'))
        if c and c.get('funded_only'): story.append(P('FUNDED PHASE ONLY · not installed for the challenge', 'badge'))
        if not c:
            story.append(P(f"This EA is in the package but has no entry in book.json: add it (slug {e['slug']}) with its rules page and stream key.", 'warn')); story.append(PageBreak()); continue
        inp = ea_inputs(pdir / e['expert'].replace('.ex5', '.mq5'), pdir / e['settings'])
        setvals = {r['name']: (r['value'], r['shown']) for r in inp['strategy']}
        setvals.update({x['name']: (x['value'], x['value']) for x in inp['set_only']})
        rp = HERE / c['rules']
        if rp.exists():
            fl = md_flow(rp, setvals, e['label']); story += [x for x in fl if getattr(x, 'style', None) is None or x.style.name not in ('h1', 'sub')]
        else:
            story.append(P(f'Rules page missing: {c["rules"]}', 'warn'))
        story.append(P('Installed inputs (code default in grey when the profile changes it)', 'h2'))
        story.append(P('Inputs of a shared engine that this strategy does not read are listed too; they have no effect.', 'small'))
        changed = [r for r in inp['strategy'] if r['changed']]; same = [r for r in inp['strategy'] if not r['changed']]
        rws = [['Input', 'Installed', 'Code default', 'Meaning (source comment)']]
        for r in changed:
            rws.append([Paragraph(f"<b>{esc(r['name'])}</b>", S['cell']), Paragraph(f"<b>{esc(r['shown'])}</b>", S['cell']), Paragraph(f"<font color='#6b7280'>{esc(r['default_shown'])}</font>", S['cell']), esc(r['comment'])])
        for r in same:
            rws.append([r['name'], r['shown'], '=', r['comment']])
        for x in inp['set_only']:
            rws.append([x['name'], x['value'], '(not in source)', ''])
        story.append(table(rws, [48 * mm, 32 * mm, 26 * mm, 69 * mm], zebra=False))
        cno = {k: v for k, v in inp['helpers'].items() if k.startswith('InpCalyx')}
        if cno: story.append(P('Profile helper switches (set at install): ' + ', '.join(f'{k}={v}' for k, v in cno.items()), 'small'))

        t = [x for x in full if x['ea'] == c['stream_key']]
        story.append(P('Results, ' + SPAN + ' (' + c.get('stream_type', 'native MT5 ledger') + ', 1R per trade, weekend flat applied)', 'h2'))
        if not t:
            story.append(P(f"No trades for stream key {c['stream_key']} in the profile stream.", 'warn'))
        else:
            story.append(table(stats_rows(t), [30 * mm] + [14.5 * mm] * 10))
            story.append(P('Year by year', 'h2')); story.append(table(year_table(t), [30 * mm] + [14.5 * mm] * 10))
            story.append(equity_chart(t, CH / f"{e['slug']}.png", f"{e['label']}, cumulative R"))
            rows, verdict = mc_rows(t)
            if rows:
                story.append(KeepTogether([P('Three-way Monte Carlo', 'h2'), table(rows, [95 * mm, 40 * mm, 40 * mm]), P('Verdict: ' + verdict, 'small')]))
        sr = None if CFG.get('current_only') else single_rows(c.get('single_key', c['stream_key']), single)
        if sr:
            story.append(KeepTogether([P('Alone on its own FTMO 1-Step $100k account (no guard)', 'h2'), table(sr, [30 * mm] + [24 * mm] * 6), P(CFG['single_note'], 'small')]))
        story.append(PageBreak())
    missing = [s for s in eacfg if s not in {e['slug'] for e in pkg['entries']}]
    if missing:
        story.append(P('Listed in book.json but NOT in the installed package (removed from the profile?): ' + ', '.join(missing), 'warn'))

    # ---- verification / limitations / questions (no file names: the reviewer gets the files separately)
    story.append(P('4. Verification and limitations', 'h1'))
    bad = [c for c in CHECKS if c['mismatches']]
    for t_ in CFG['verification']:
        story.append(Paragraph('•&nbsp;&nbsp;' + inline(t_), S['li']))
    story.append(Paragraph('•&nbsp;&nbsp;' + inline(f"Rule check: {sum(c['input_refs'] for c in CHECKS)} input values written in {len(CHECKS)} rules pages were compared with the installed settings; "
                 f"{'no mismatches' if not bad else str(len(bad)) + ' page(s) with mismatches (shown in red on the page)'}."), S['li']))
    story.append(P('Limitations', 'h2'))
    for t_ in CFG['limitations']:
        story.append(Paragraph('•&nbsp;&nbsp;' + inline(t_), S['li']))
    story.append(P('5. Questions for the reviewer', 'h1'))
    for k_, grp in enumerate(CFG['questions'], 1):
        if isinstance(grp, str): story.append(Paragraph(f'{k_}.&nbsp;&nbsp;' + inline(grp), S['li'])); continue
        story.append(P(f"{k_}. {grp['title']}", 'h2'))
        for t_ in grp['items']: story.append(Paragraph('•&nbsp;&nbsp;' + inline(t_), S['li']))

    pdf = OUT / CFG['pdf_name']
    doc = SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=17 * mm, bottomMargin=14 * mm,
                            title=CFG['title'], author='Calyx research')

    logo = BASE.parent / 'EA store' / 'static' / 'images' / 'calyx-logo.jpg'

    def cover_bg(cv, d):
        w, h = A4; cv.saveState(); cv.setFillColor(NIGHT); cv.rect(0, 0, w, h, stroke=0, fill=1)
        for k_ in range(60):   # soft radial glow, top right (website hero)
            cv.setFillColor(colors.Color(0.09, 0.36, 0.28, alpha=0.012)); cv.circle(w * 0.78, h * 0.80, 150 * mm - k_ * 2.3 * mm, stroke=0, fill=1)
        if logo.exists(): cv.drawImage(str(logo), 15 * mm, h - 52 * mm, width=26 * mm, height=39 * mm, preserveAspectRatio=True, mask='auto')
        cv.setFont('Display', 15); cv.setFillColor(colors.white); cv.drawString(46 * mm, h - 30 * mm, 'CALYX')
        cv.setFont('Consolas', 7.5); cv.setFillColor(MINT); cv.drawString(46 * mm, h - 35 * mm, 'SYSTEMATIC TRADING RESEARCH')
        for k_ in range(100):   # lime -> mint bar (website primary button gradient)
            t_ = k_ / 99; cv.setFillColor(colors.Color((196 + (126 - 196) * t_) / 255, (255 + (247 - 255) * t_) / 255, (99 + (199 - 99) * t_) / 255))
            cv.rect(15 * mm + k_ * 1.8 * mm, 22 * mm, 1.85 * mm, 1.2 * mm, stroke=0, fill=1)
        cv.setFont('Body', 7); cv.setFillColor(colors.HexColor('#789089')); cv.drawString(15 * mm, 15 * mm, f"{pkg['version']} · research only · not investment advice")
        cv.restoreState()

    def page_bg(cv, d):
        w, h = A4; cv.saveState(); cv.setFillColor(NIGHT); cv.rect(0, h - 9 * mm, w, 9 * mm, stroke=0, fill=1)
        cv.setFillColor(MINT); cv.rect(0, h - 9.4 * mm, w, 0.4 * mm, stroke=0, fill=1)
        cv.setFont('Display', 8.5); cv.setFillColor(colors.white); cv.drawString(15 * mm, h - 6 * mm, 'CALYX')
        cv.setFont('Consolas', 7); cv.setFillColor(MINT); cv.drawString(30 * mm, h - 6 * mm, CFG['title'].upper())
        cv.setFont('Body', 7); cv.setFillColor(MUTED); cv.drawString(15 * mm, 8 * mm, f"{pkg['version']} · research only, not a forecast")
        cv.drawRightString(195 * mm, 8 * mm, f'{d.page}'); cv.restoreState()
    doc.build(story, onFirstPage=cover_bg, onLaterPages=page_bg)
    (OUT / 'CHECKS.json').write_text(json.dumps(CHECKS, indent=1), encoding='utf-8')
    print('PDF', pdf, 'rule-check mismatches:', sum(len(c['mismatches']) for c in CHECKS))
    for c in CHECKS:
        for m in c['mismatches']: print('  MISMATCH', c['ea'], m)


def noguard_section():
    ng = CFG['noguard']; out = [P('Previous 13-EA roster: no guard on FTMO 1-Step (12 and 13 EAs)', 'h1'), P(ng['note'], 'sub')]
    hdr = ['Risk per trade', 'Funded <= 30 d', '<= 60 d', '<= 90 d', '<= 180 d', 'Median days', 'Funded on 1st challenge', 'Challenges bought (36 m)', 'Net $/month median', '3 y total p10 / p90', 'Lose money 36 m']
    W = [17 * mm, 14 * mm, 13 * mm, 13 * mm, 14 * mm, 14 * mm, 17 * mm, 17 * mm, 18 * mm, 25 * mm, 15 * mm]

    def rows(path, risks=None):
        d = json.loads((BASE / path).read_text()); r = [hdr]
        for k, v in sorted(d.items(), key=lambda kv: float(kv[0].split('@')[1])):
            if not k.startswith('FTMO_1S'): continue
            rk = k.split('@')[1]
            if risks and rk not in risks: continue
            m = v['mc']; fw = m['funded_within']
            r.append([rk + '%'] + [f(fw[x], 1, True) for x in ('30', '60', '90', '180')] + [f(m['first_funded_day_median'], 0), f(m['one_attempt_share'], 1, True), f(m['buys_mean'], 1),
                     usd(m['monthly_median']), usd(m['total_p10']) + ' / ' + usd(m['total_p90']), f(m['loss_36m'], 1, True)])
        return r
    for lab, k in (('12 EAs (challenge roster, without Relative Strength)', 'f13'), ('13 EAs (with Relative Strength)', 'f14')):
        out += [P(lab, 'h2'), table(rows(ng[k]), W)]
    out.append(P('Cost stress: + 0.05R cost on every trade', 'h2'))
    r = [['Version'] + hdr]
    for lab, k in (('12 EAs', 'f13_cost'), ('13 EAs', 'f14_cost')):
        for x in rows(ng[k], ('0.5', '0.75'))[1:]: r.append([lab] + x)
    out.append(table(r, [14 * mm] + [w * 0.92 for w in W]))
    out.append(P('Reading: 0.5% is the best no-guard risk (highest income, no run loses money over 36 months). From 0.75% up, breaches and new challenge fees eat the profit. '
                 'Compared with the guard at 0.5%, no guard is funded a little faster but about 1 in 6 challenges breaches before funding. Without the guard, Relative Strength lowers '
                 'the first-challenge pass rate (83% to 71%) and the income, which supports keeping it for the funded phase.', 'small'))
    out.append(PageBreak())
    return out


def pass_section(g):
    """Owner 2026-12-15: challenge pass rate of this profile with and without the guard (Monte Carlo, $100k, 0.5%)."""
    if not g.get('challenge_noguard'): return []
    out = [P('Challenge pass rate: with and without the guard', 'h2'),
           P(CFG.get('pass_note', 'FTMO 1-Step $100k challenge, 0.5% per trade, Monte Carlo 2,000 paths; the challenge roster (Relative Strength off). Without the guard = FTMO rules only, same trades.'), 'small')]
    rows = [['Version', 'Pass within 30 / 60 / 90 / 180 days', 'Challenge failed', 'Median days to pass', 'History, all starts: pass <= 180 d / failed']]
    for lab, k in (('With guard', 'challenge'), ('Without guard', 'challenge_noguard'), ('With guard, old 2026-11 guard model (check)', 'challenge_frozen')):
        if k not in g: continue
        ch = json.loads((BASE / g[k]).read_text()); m = ch['mc']; h = ch['hist']['all']
        rows.append([lab, ' / '.join(f(100 * m[x], 1) for x in ('pass_30', 'pass_60', 'pass_90')) + ' / <b>' + f(100 * m['pass_180'], 1, True) + '</b>',
                     '<b>' + f(100 * m['breach'], 1, True) + '</b>', f(m['median_days'], 0), f(100 * h['pass_180'], 1, True) + ' / ' + f(100 * h['breach'], 1, True)])
    rows = [rows[0]] + [[Paragraph(inline(c) if '<b>' not in c else c, S['cell']) for c in row] for row in rows[1:]]
    out.append(table(rows, [30 * mm, 50 * mm, 28 * mm, 30 * mm, 42 * mm], bold_first_col=True))
    return out


def rs_section(full, g):
    """Relative Strength: removed 2026-12-15 (owner). Stream and guarded FTMO 1-Step results with and without it, from CFG['rs_stream'] (the 13-stream file)."""
    rs = {'rel-strength'}
    if CFG.get('rs_stream'):
        d = json.loads((BASE / CFG['rs_stream']).read_text())
        full = [dict(ea=c['ea'], op=c['op'], cl=c['cl'] or c['op'], R=r_of(c), symbol=c['symbol'], side=c['side'], day=utc(c['op']).strftime('%Y-%m-%d')) for c in d['candidates']]
    out = [P('Relative Strength: removed (with vs without)', 'h1'),
           P('Owner decision 2026-12-15: Relative Strength is removed from the profile in both phases. The tables show why: the same guard settings (0.5%) with and without it.', 'sub')]
    base = [x for x in full if x['ea'] not in rs]
    rows = [['Trades (native, 1R each)', 'Trades', '/month', '/day', 'R ' + SPAN, 'PF', 'Win %', 'Closed DD R', 'Worst day R', 'R OOS', 'R last 12 m']]
    nb = len({x['ea'] for x in base}); nf = len({x['ea'] for x in full})
    for lab, t in ((f'Profile now ({nb} trade streams)', base), (f'With Relative Strength ({nf} streams)', full)):
        a = stats(t, WIN[0][1], WIN[0][2]); o = stats(t, WIN[3][1], WIN[3][2]); l = stats(t, WIN[4][1], WIN[4][2])
        rows.append([lab, f(a['n'], 0), f(a['pm']), f(a['pd'], 2), f(a['R'], 1, sign=True), f(a['PF'], 2), f(a['win']), f(a['dd']), f(a['wd'], 2), f(o['R'], 1, sign=True), f(l['R'], 1, sign=True)])
    out.append(table(rows, [38 * mm] + [13.7 * mm] * 10))
    if not g.get('challenge_rs'):
        out.append(P(CFG['rs_note'], 'small')); out.append(PageBreak()); return out
    ch0, ch1 = (json.loads((BASE / g[k]).read_text()) for k in ('challenge', 'challenge_rs'))
    out.append(P('Guarded FTMO 1-Step challenge, $100k, 0.5% (Python replay of the guard)', 'h2'))
    rows = [['Version', 'Starts', 'Pass <= 30 d', '<= 60 d', '<= 90 d', '<= 180 d', 'Account lost', 'Median days']]
    for lab, ch in (('12 EAs', ch0), ('13 EAs (+ RS)', ch1)):
        for sl, m in (('Monte Carlo', ch['mc']), ('History, all starts', ch['hist']['all'])):
            rows.append([lab, sl] + [f(100 * m[x], 1, True) for x in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach')] + [f(m['median_days'], 0)])
    out.append(table(rows, [30 * mm, 30 * mm] + [19 * mm] * 6))
    if not (BASE / g['funded_rs']).exists():   # 2026-12-22: funded rerun may still be running
        out.append(P('Funded result with Relative Strength: not available when this report was built.', 'small')); out.append(P(CFG['rs_note'], 'small')); out.append(PageBreak()); return out
    fu0, fu1 = (json.loads((BASE / g[k]).read_text()) for k in ('funded', 'funded_rs'))   # 2026-12-15: headline 'funded' = installed roster
    out.append(P(CFG.get('rs_funded_label', 'Guarded FTMO 1-Step funded, $100k, 0.5% (reward every 14 days, guard re-based after each reward)'), 'h2'))
    rows = [['Version', 'Starts', '$/month while alive (median)', 'Total median', 'Total p25 / p75', 'First reward day / $', 'Lost by 12 m / end', 'Trades / month']]
    for lab, fu in (('12 EAs', fu0), ('13 EAs (+ RS)', fu1)):
        for sl in ('mc', 'hist'):
            m = fu[sl]
            rows.append([lab, 'Monte Carlo' if sl == 'mc' else 'History', '$' + f(m['monthly_income_while_alive_median'], 0), '$' + f(m['income_total_median'], 0),
                         '$' + f(m['income_total_p25'], 0) + ' / $' + f(m['income_total_p75'], 0), f(m['first_payout_day_median'], 0) + ' / $' + f(m['first_payout_median'], 0),
                         f(100 * m['ended_by_12m'], 1, True) + ' / ' + f(100 * m['ends_breach'], 1, True), f(m['trades_per_month_alive_median'], 1)])
    out.append(table(rows, [24 * mm, 20 * mm, 24 * mm, 20 * mm, 30 * mm, 24 * mm, 22 * mm, 16 * mm]))
    out.append(P(CFG['rs_note'], 'small'))
    out.append(PageBreak())
    return out


def fullpath_section():
    """Owner 2026-12-20: start an FTMO 1-Step account today: challenge -> funded -> first reward, $10k / $100k, with and without the guard."""
    c = CFG.get('fullpath')
    if not c: return []
    R = json.loads((BASE / c['summary']).read_text())
    out = [P('Starting an FTMO 1-Step account: pass, first reward and its size', 'h1'), P(c['sub'], 'sub')]
    rows = [['Account', 'Starts', 'Pass <= 60 / 90 / 180 d', 'Passed (ever)', 'Challenge lost', 'Days to pass: median (p25-p75)', 'First reward reached',
             'Funded lost before reward', 'Day of first reward from start: median (p25-p75)', 'First reward: median (p25-p75)']]
    for size in ('10k', '100k'):
        for gl in ('guard', 'NO guard'):
            for w, wl in c.get('windows', (('all 2019-26', 'all starts'), ('2019-23', 'dev 2019-23'), ('2024', 'validation 2024'), ('last 2y', 'last 2 years'))):
                x = R[f'{size} {gl} {w}']
                rows.append([f"${size} {'guard' if gl == 'guard' else 'no guard'} - {wl}", f(x['n'], 0),
                             ' / '.join(f(x[k], 1, True) for k in ('pass60', 'pass90', 'pass180')), f(x['pass_any'], 1, True), f(x['ch_breach'], 1, True),
                             f"{x['pass_med']} ({x['pass_p25']}-{x['pass_p75']})", f(x['paid_pct'], 1, True), f(x['funded_breach_before_payout'], 1, True),
                             f"{x['payout_day_med']} ({x['payout_day_p25']}-{x['payout_day_p75']})" if x['payout_day_med'] else '-',
                             (usd(x['payout_med']) + ' (' + usd(x['payout_p25']) + '-' + usd(x['payout_p75']) + ')') if x['payout_med'] else '-'])
    out.append(table(rows, [40 * mm, 11 * mm, 24 * mm, 13 * mm, 13 * mm, 20 * mm, 14 * mm, 15 * mm, 24 * mm, 28 * mm], font=6.2, bold_first_col=True))
    out.append(P(c['note'], 'small'))
    if c.get('reading'): out.append(P(c['reading'], 'body'))
    out.append(PageBreak())
    return out


def live_check_section():
    """Owner 2026-12-20: live demo trades vs the sim, trade by trade."""
    c = CFG.get('live_check')
    if not c: return []
    wk = json.loads((BASE / c['week']).read_text()); lg = json.loads((BASE / c['since']).read_text())
    drop = set(c.get('drop_eas', [])); wk = [x for x in wk if x['ea'] not in drop]; lg = [x for x in lg if x['ea'] not in drop]   # 2026-12-22: EAs no longer in the profile
    out = [P('Forward check: live demo account vs the simulation', 'h1'), P(c['sub'], 'sub')]

    def summ(r):
        both = [x for x in r if x['live_R'] is not None]; cl = [x for x in both if 'OPEN' not in (x['live_exit'] or '')]
        same = [x for x in cl if x['live_close'] == x['sim_close']]
        return [str(len(both)), str(sum(1 for x in r if x['live_net'] is not None and x['sim_R'] is None)), str(sum(1 for x in r if x['live_net'] is None)),
                f'{len(same)} of {len(cl)}', f(sum(abs(x['live_R'] - x['sim_R']) for x in same) / max(1, len(same)), 3),
                f(sum(x['live_R'] for x in cl), 2, sign=True), f(sum(x['sim_R'] for x in cl), 2, sign=True)]
    rows = [['Window', 'Matched trades', 'Live only', 'Sim only', 'Same exit minute', 'Avg |R difference| (same exit)', 'Matched R live', 'Matched R sim']]
    rows.append([c['week_label']] + summ(wk)); rows.append([c['since_label']] + summ(lg))
    out.append(table(rows, [44 * mm, 18 * mm, 14 * mm, 14 * mm, 20 * mm, 26 * mm, 20 * mm, 20 * mm], bold_first_col=True))
    out.append(P('Last full week, trade by trade (Prague time)', 'h2'))
    rows = [['EA', 'Side', 'Live open', 'Sim open', 'Live entry', 'Sim entry', 'Live close', 'Sim close', 'Live R', 'Sim R', 'Live exit']]
    lab = dict(CFG.get('ea_labels', {})); lab.update(c.get('labels', {}))
    for x in wk:
        rows.append([lab.get(x['ea'], x['ea']), x['side'], x['live_open'], x['sim_open'], f(x['live_px'], 2) if x['live_px'] else '-', f(x['sim_px'], 2) if x['sim_px'] else '-',
                     x['live_close'], x['sim_close'] + (' (weekend flat)' if x['sim_flat_cut'] else ''), f(x['live_R'], 2, sign=True) if x['live_R'] is not None else (usd(x['live_net']) if x['live_net'] is not None else '-'),
                     f(x['sim_R'], 2, sign=True) if x['sim_R'] is not None else '-', (x['live_exit'] or 'EA').replace('[', '').replace(']', '')])
    out.append(table(rows, [33 * mm, 10 * mm, 18 * mm, 18 * mm, 16 * mm, 16 * mm, 18 * mm, 27 * mm, 12 * mm, 11 * mm, 22 * mm], font=6.0, bold_first_col=True))
    out.append(P(c['note'], 'small'))
    for t in c.get('differences', []): out.append(P('- ' + t, 'small'))
    out.append(PageBreak())
    return out


def loo_section():
    """Owner 2026-12-15: per-EA breakdown + leave-one-out (Best 1-Step Leave One Out 2026-12-15)."""
    c = CFG.get('loo')
    if not c: return []
    d = BASE / c['dir']; bd = json.loads((d / 'BREAKDOWN.json').read_text()); lo = json.loads((d / 'LOO.json').read_text()) if (d / 'LOO.json').exists() else None
    lab = dict(CFG.get('ea_labels', {})); lab.update(c.get('labels', {}))
    out = [P(c.get('title', 'Each EA\'s share, and what happens if one is removed'), 'h1'), P(c['sub'], 'sub'), P('Per-EA breakdown (1R per trade, no guard, 2019-07-16 to 2026-12-15)', 'h2')]
    rows = [['EA', 'Trades', '/month', '/day', 'R', 'PF', 'Win %', 'R dev', 'R val', 'R OOS', 'R last 12 m', 'Corr. with the rest', 'R on the 20 worst days']]
    for k, e in sorted(bd['eas'].items(), key=lambda kv: -kv[1]['windows']['all']['R']):
        w = e['windows']; a = w['all']
        rows.append([lab.get(k, k), f(a['n'], 0), f(a['pm']), f(a['pd'], 2), f(a['R'], 1, sign=True), f(a['PF'], 2), f(a['win']), f(w['dev']['R'], 1, sign=True),
                     f(w['val']['R'], 1, sign=True), f(w['oos']['R'], 1, sign=True), f(w['last12m']['R'], 1, sign=True), f(e['corr_rest'], 2),
                     f(e['worst20_R'], 1, sign=True) + f" ({e['worst20_days_losing']})"])
    a = bd['profile']['all']
    rows.append(['Whole profile', f(a['n'], 0), f(a['pm']), f(a['pd'], 2), f(a['R'], 1, sign=True), f(a['PF'], 2), f(a['win']), '', '', '', '', '', f"worst day {f(a['wd'], 2)}"])
    out.append(table(rows, [36 * mm, 11 * mm, 10 * mm, 9 * mm, 13 * mm, 9 * mm, 10 * mm, 12 * mm, 11 * mm, 12 * mm, 13 * mm, 14 * mm, 18 * mm], font=6.6, bold_first_col=True))
    out.append(P(c['breakdown_note'], 'small'))
    if not lo:
        out.append(P('Leave-one-out FTMO simulations not finished when this report was built.', 'small')); out.append(PageBreak()); return out
    out.append(P('Guarded FTMO 1-Step $100k at 0.5%: profile without one EA', 'h2'))
    rows = [['Without', 'Challenge MC: pass <= 60 / 180 d', 'Lost', 'Median days', 'History pass <= 180 d: all / dev / OOS', 'Funded MC $/month', '3-year median / mean', 'Lost <= 12 m', 'Rule']]
    def row(name, x, ok):
        m, h, u = x['ch_mc'], x['ch_hist'], x['fu_mc']
        return [name, f(100 * m['pass_60'], 1, True) + ' / ' + f(100 * m['pass_180'], 1, True), f(100 * m['breach'], 1, True), f(m['median_days'], 0),
                ' / '.join(f(100 * h[s]['pass_180'], 1, True) for s in ('all', 'dev', 'oos')), '$' + f(u['monthly_income_while_alive_median'], 0),
                '$' + f(u['income_total_median'] / 1000, 1) + 'k / $' + f(u['income_total_mean'] / 1000, 1) + 'k', f(100 * u['ended_by_12m'], 1, True), ok]
    rows.append(row('Nothing (current 12 EAs)', lo['baseline'], 'baseline'))
    for k, x in sorted(lo['remove'].items(), key=lambda kv: -kv[1]['fu_mc']['income_total_median']):
        rows.append(row(lab.get(k, k), x, 'REMOVE' if x['ok'] else 'keep'))
    for k, x in lo.get('combos', {}).items():
        rows.append(row(' + '.join(lab.get(e, e) for e in x['removed']), x, 'REMOVE' if x['ok'] else 'keep'))
    out.append(table(rows, [38 * mm, 24 * mm, 11 * mm, 13 * mm, 30 * mm, 17 * mm, 23 * mm, 14 * mm, 13 * mm], font=6.6, bold_first_col=True))
    out.append(P(c['rule_note'], 'small'))
    if c.get('result_note'): out.append(P(c['result_note'], 'body'))
    out.append(PageBreak())
    return out


def corr_chart(pkg, eacfg, stream):
    labels, keys = [], []
    for e in pkg['entries']:
        k = eacfg.get(e['slug'], {}).get('stream_key')
        if k: labels.append(e['label'][:22]); keys.append(k)
    days = sorted({x['day'] for x in stream}); idx = {d: i for i, d in enumerate(days)}
    M = np.zeros((len(days), len(keys)))
    for x in stream:
        if x['ea'] in keys: M[idx[x['day']], keys.index(x['ea'])] += x['R']
    C = np.corrcoef(M.T)
    fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=150)
    im = ax.imshow(C, cmap='BrBG_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(keys))); ax.set_xticklabels(labels, rotation=60, ha='right', fontsize=6); ax.set_yticks(range(len(keys))); ax.set_yticklabels(labels, fontsize=6)
    for i in range(len(keys)):
        for j in range(len(keys)):
            ax.text(j, i, f'{C[i, j]:.2f}', ha='center', va='center', fontsize=5, color='white' if abs(C[i, j]) > 0.5 else '#111827')
    ax.set_title('Daily R correlation between EAs (days with trades, 2021-10 to 2026-10)', fontsize=8, loc='left', color='#0b1715')
    fig.colorbar(im, ax=ax, shrink=0.7).ax.tick_params(labelsize=6); fig.tight_layout(); p = CH / 'correlation.png'; fig.savefig(p); plt.close(fig)
    off = C[~np.eye(len(keys), dtype=bool)]
    return KeepTogether([Image(str(p), width=170 * mm, height=127 * mm), P(f'Average pairwise daily correlation {off.mean():.3f}; highest {off.max():.2f}.', 'small')])


if __name__ == '__main__':
    main()
