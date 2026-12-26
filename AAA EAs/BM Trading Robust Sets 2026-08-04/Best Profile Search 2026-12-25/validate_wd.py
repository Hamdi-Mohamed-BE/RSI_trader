"""Steady 12 as built (BTC weekdays only): all starts + the 2020 / 2026 paths. -> RES-P3_WD.json, PATHSTATS / PATH files via path2020.py / pathstats.py."""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import sim
if __name__ == '__main__':
    sim.RUNS = {'P3_WD': ('P3_WD', 3, 0, 0)}; sim.one('P3_WD', 11)
