# READ-ONLY (owner 2026-12-30: "for today so far show me new profile today results (open and closed trades)"). Attaches only to the already-running terminal
# (refuses otherwise); FTMO day = Prague midnight (23:00 UTC in winter). No login / server printed. Magic -> EA name from the installed profile SET files.
import glob, json, re, subprocess, sys
from datetime import datetime, timezone, timedelta
import MetaTrader5 as mt5
UTC = timezone.utc; P = r'C:\Program Files\MetaTrader 5\terminal64.exe'
if 'terminal64.exe' not in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq terminal64.exe'], capture_output=True, text=True).stdout: sys.exit('MT5 not running - not starting it')
names = {}
for d in sys.argv[1:]:
    for f in glob.glob(d + r'\*.set'):
        t = open(f, encoding='utf-16' if open(f, 'rb').read(2) == b'\xff\xfe' else 'utf-8', errors='replace').read()
        m = re.search(r'^InpMagic=(\d+)', t, re.M); k = re.sub(r'^[A-Z0-9]+-', '', f.split('\\')[-1][:-4])
        if m: names.setdefault(int(m[1]), k)
        for m2 in re.finditer(r'^FTMOStopOrderMagic=(\d+)', t, re.M): names.setdefault(int(m2[1]), k)
assert mt5.initialize(path=P), mt5.last_error()
a = mt5.account_info(); t0 = datetime(2026, 12, 29, 23, tzinfo=UTC); now = datetime.now(UTC) + timedelta(hours=1)
out = dict(account_type='FTMO' if 'FTMO' in a.server else 'other', balance=a.balance, equity=a.equity, day_start_utc=str(t0), closed=[], open=[], pending=[])
deals = mt5.history_deals_get(t0, now) or []
for x in deals:
    if x.entry in (1, 3):
        out['closed'].append(dict(time=str(datetime.fromtimestamp(x.time, UTC))[:19], ea=names.get(x.magic, f'magic {x.magic}' if x.magic else 'manual'), symbol=x.symbol,
                                  side='buy' if x.type == 1 else 'sell', vol=x.volume, pnl=round(x.profit + x.commission + x.swap, 2), comment=x.comment))
for x in mt5.positions_get() or []:
    out['open'].append(dict(opened=str(datetime.fromtimestamp(x.time, UTC))[:19], ea=names.get(x.magic, f'magic {x.magic}' if x.magic else 'manual'), symbol=x.symbol,
                            side='buy' if x.type == 0 else 'sell', vol=x.volume, entry=x.price_open, sl=x.sl, now=x.price_current, pnl=round(x.profit + x.swap, 2)))
for x in mt5.orders_get() or []:
    out['pending'].append(dict(ea=names.get(x.magic, f'magic {x.magic}'), symbol=x.symbol, type=x.type, vol=x.volume_initial, price=x.price_open, sl=x.sl))
mt5.shutdown(); print(json.dumps(out, indent=1))
