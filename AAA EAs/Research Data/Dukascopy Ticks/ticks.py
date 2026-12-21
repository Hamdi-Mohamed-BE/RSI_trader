"""Reader for the shared Dukascopy tick store (download.py). load(symbol, day) -> (t ms int64, bid float64, ask float64); span(symbol, start, end) concatenates days.
USDJPY before 2026-12-05 lives in the Gotobi store (Common\\Files\\CalyxDuka\\USDJPY_<year>.bin, MT5 import format) - not read here."""
import os
from datetime import date, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxTicks'


def load(symbol, day):
    f = ROOT / symbol / f'{day}.npz'
    if not f.exists(): return np.zeros(0, np.int64), np.zeros(0), np.zeros(0)
    z = np.load(f); t = np.concatenate([z['t0'], z['t0'][0] + np.cumsum(z['dt'], dtype=np.int64)])
    bi = np.concatenate([z['b0'], z['b0'][0] + np.cumsum(z['db'], dtype=np.int64)]); b = bi / 1000.0; a = (bi + z['s']) / 1000.0
    return t, b, a


def span(symbol, start, end):
    d, parts = date.fromisoformat(str(start)), []
    while d < date.fromisoformat(str(end)):
        parts.append(load(symbol, d)); d += timedelta(days=1)
    return tuple(np.concatenate([p[i] for p in parts]) for i in range(3))
