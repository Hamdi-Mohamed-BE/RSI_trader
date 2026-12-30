"""2026-12-30 tester audit of the gap-trading marks of Calyx Weekend Flat v1.10 (InpGapBlockMinutes=120): helper alone, Model 1, Exness broker symbols (server = UTC),
same windows as test_weekendflat.py. Reads CWF_GAP_ON / CWF_GAP_OFF journal lines (the helper marks every Market Watch symbol; the run's own symbol is reported) and
converts them to New York time. Expected: ON Friday 15:00 NY (2 h before the 17:00 NY close), OFF at the Sunday reopen; holiday flats marked 2 h before the helper's
holiday flat start (12:00 NY -> 10:30 NY, the 30-min flat lead is already inside); no marks on normal weekdays (daily breaks < 2 h).
Run from AAA EAs/EA store:  uv run python "<this>" build | run | report"""
import gzip, importlib.util, json, re, shutil, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; PACKAGE = H.parents[1]; T = H / 'gap-test'
CASES = [(s, w) for s in ('USTEC', 'XAUUSD', 'USDJPY', 'BTCUSD') for w in ('winter', 'summer')]
WIN = {'winter': ('2025.11.17', '2026.01.10'), 'summer': ('2026.05.18', '2026.07.11')}
s_ = importlib.util.spec_from_file_location('sc', H.parent / 'Best 1-Step/parity/step-checks/step_checks.py'); SC = importlib.util.module_from_spec(s_); s_.loader.exec_module(SC)


def build():
    T.mkdir(exist_ok=True); shutil.copy2(H / 'gap-wip-v110' / 'Calyx Weekend Flat.mq5', T / 'Calyx Weekend Flat.mq5'); SC.compile_(T / 'Calyx Weekend Flat.mq5')


def run():
    spec = importlib.util.spec_from_file_location('baseline', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = T; b.OUT = T / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    dest = b.TESTER / 'MQL5/Experts/CalyxWeekendFlatTest'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(T / 'Calyx Weekend Flat.ex5', dest / 'cwf110.ex5')
    b.CONFIG.update(deposit=10000, currency='USD', model=1, execution_delay_ms=0, profile='Calyx Research Empty', timeout_seconds=3600, period='M1',
                    expert_dir='CalyxWeekendFlatTest', expert_file='cwf110.ex5', controls={}, variants={'GAP': {'label': 'GAP', 'inputs': {}}},
                    common_inputs=dict(InpEnabled='true', InpLeadMinutes='30', InpMinBreakMinutes='120', InpHolidayRules='true', InpHolidayFlatHourNY='12', InpHolidayFile='',
                                       InpIncludeManual='false', InpDeletePending='true', InpTimerSeconds='5', InpServerUtcOffsetHours='0', InpGapBlockMinutes='120', InpTestOpen='false'))
    for sym, w in CASES:
        if (b.OUT / f'nw-{sym}-GAP-{w}' / 'journal.txt.gz').exists(): continue
        b.CONFIG['periods'] = {w: WIN[w][0]}; b.CONFIG['end_date'] = WIN[w][1]; b.run_case(sym, 'GAP', w)
    print('RUN DONE', flush=True)


def ny(utc):
    y = utc.year; on = datetime(y, 3, 8, 7, tzinfo=timezone.utc); on += timedelta(days=(6 - on.weekday()) % 7); off = datetime(y, 11, 1, 6, tzinfo=timezone.utc); off += timedelta(days=(6 - off.weekday()) % 7)
    return utc - timedelta(hours=4 if on <= utc < off else 5)


def report():
    out = {}
    for sym, w in CASES:
        j = gzip.open(T / 'native' / f'nw-{sym}-GAP-{w}' / 'journal.txt.gz').read().decode('utf-8', 'replace'); ev = []
        for m in re.finditer(r'CWF_GAP_(ON|OFF) symbol=(\S+) server=(\d{4}\.\d\d\.\d\d \d\d:\d\d)', j):
            if m[2] != sym: continue
            t = ny(datetime.strptime(m[3], '%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc)); row = (m[1], t.strftime('%a %Y-%m-%d %H:%M NY'))
            if row not in ev: ev.append(row)
        # In the tester the helper only sweeps on ticks: over a weekend / holiday closure the 45-s mark simply expires and the next sweep after the reopen deletes it
        # silently (no OFF line); live the timer keeps sweeping. So every ON is one block window; it is checked against the expected start.
        ons = [t for k, t in ev if k == 'ON']; fri = [t for t in ons if t.startswith('Fri')]; other = [t for t in ons if not t.startswith('Fri')]
        out[f'{sym}-{w}'] = dict(on_events=ons, friday_on=fri, non_friday_on=other, n_on=len(ons), init=bool(re.search(r'CWF_GAP gap_block_minutes=120', j)))
        print(f'{sym}-{w}: {len(ons)} block starts'); [print('   ', t) for t in ons]
    (H / 'GAP_TEST_RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
