"""Native MT5 period runs for the research listings added 2026-12-09 (owner: "add all new strategies" to the website).

Same rule as the 2026-11-10 listings (Merge 1Step 60d Search 2026-11-10/build_web.py): every website period (6m, 1y, 3y, 5y) is its own
standalone $10,000 native MT5 run ending END, using the study's identical tester.ini and SET (only dates and report path change),
after checking the installed EX5 is byte-identical to the study EA (tools/health_sync.run_case).
Output: data/research-listings-20261209/<slug>/<period>.{htm.gz,trades.json,metrics.json,meta.json}. Then run tools/build_research_listings.py.
Run from AAA EAs/EA store:  uv run python tools/research_listing_runs.py
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import health_sync as H  # noqa: E402

OUT = ROOT / "data" / "research-listings-20261209"
END = date(2026, 12, 9)
PERIODS = {"6m": date(2026, 6, 9), "1y": date(2025, 12, 9), "3y": date(2023, 12, 9), "5y": date(2021, 12, 9)}
# Gotobi runs on the Dukascopy real-tick custom symbol, which ends 2026-12-05 (Exness generated ticks are not usable for a 12-pip stop).
GOTOBI_END = date(2026, 12, 5)
GOTOBI_PERIODS = {"6m": date(2026, 6, 5), "1y": date(2025, 12, 5), "3y": date(2023, 12, 5), "5y": date(2021, 12, 5)}
SLUGS = ["usdjpy-gotobi", "gold-breakout-ql-a", "morning-momentum", "relative-strength", "nasdaq-efficiency-breakout", "noise-band-wide", "noise-area-paper", "uk100-monday-dip"]


def main() -> int:
    if H.tester_busy():
        raise SystemExit("The isolated tester is already running; not starting a second run against it.")
    done = []
    for slug in SLUGS:
        end = GOTOBI_END if slug == "usdjpy-gotobi" else END
        for period, start in (GOTOBI_PERIODS if slug == "usdjpy-gotobi" else PERIODS).items():
            keep = OUT / slug
            meta_path = keep / f"{period}.meta.json"
            if meta_path.is_file():
                done.append((slug, period, "kept")); continue
            free_gb = shutil.disk_usage(OUT.anchor).free / 1e9
            if free_gb < 5:  # Model 4 tick generation needs space; the 2026-12-03 run failed at 2.8 GB free
                print(f"  STOP: only {free_gb:.1f} GB free on the disk", flush=True); done.append((slug, period, "stopped: disk")); break
            keep.mkdir(parents=True, exist_ok=True)
            print(f"RUN {slug} {period} {start} -> {end}", flush=True)
            try:
                trades, meta = H.run_case(slug, end, start=start, name=f"{slug}-{period}", keep=keep)
            except Exception as exc:
                print(f"  FAILED {exc}", flush=True); done.append((slug, period, f"failed: {exc}")); continue
            meta.update(slug=slug, period=period, start=start.isoformat(), end_exclusive=end.isoformat(), trades=len(trades))
            meta_path.write_text(json.dumps(meta, indent=1), encoding="utf-8")
            print(f"  {len(trades)} trades {meta.get('history_quality')}", flush=True)
            done.append((slug, period, "ok"))
    print("LISTING RUNS DONE", json.dumps(done))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
