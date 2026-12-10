"""Fresh native MT5 runs that bring every Strategy Health ledger up to date (owner 2026-12-09: "sync all strategies with new data").

One run per strategy from SYNC_FROM to the run date in the isolated Exness tester (never a live terminal):
  * sellable website products: the store's own evidence job runner (exact active EA + SET, Every tick Model 0, $10k, 1%), like the cache;
  * research strategies / research listings: the study's own native case re-run with the identical tester.ini and SET, only the dates and the
    report path changed (Model 4 real ticks for 2026), after checking the installed EX5 is byte-identical to the study EA.
Each result is accepted only if its trades overlap the existing ledger (trades opened from SYNC_FROM to the old ledger end) with >= 90% of the
old trades matched on open minute and side; otherwise it is written as UNVERIFIED and build_health.py does not use it.
Output: data/health/v1/sync/<slug>.json (+ report copy in data/health/v1/sync-runs/). Never touches the evidence cache, portfolios or installers.
Run from AAA EAs/EA store:  uv run python tools/health_sync.py [--slug S ...] [--end YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.strategy_health import HEALTH_ROOT  # noqa: E402

PKG = ROOT.parent / "BM Trading Robust Sets 2026-08-04"
TESTER = PKG / "_Backtests" / "MT5-DMC-20260811" / "terminal64.exe"
SYNC_FROM = date(2026, 8, 1)
SKIP = {  # calendar-bound or no-stop products: their evidence needs the audited special runners
    "news-pulse-xau": "News Pulse evidence is bound to its verified economic calendar (FXMacroData); not refreshed here.",
    "news-pulse-xag": "News Pulse evidence is bound to its verified economic calendar (FXMacroData); not refreshed here.",
    "news-pulse-btc": "News Pulse evidence is bound to its verified economic calendar (FXMacroData); not refreshed here.",
    "news-pulse-eurusd": "News Pulse evidence is bound to its verified economic calendar (FXMacroData); not refreshed here.",
    "usdjpy-gotobi": "Ledger is Dukascopy real ticks to 2026-12-05 (custom symbol); already current.",
    "gold-overnight-value-area": "Evidence comes from the audited Gold Value Area pipeline; not refreshed here.",
}
# research cases: slug -> (study native case folder, research risk %, EA file in the study, installed expert path relative to MQL5/Experts)
CASES = {
    "usdjpy-gotobi": "USDJPY Gotobi PLB Raw 2026-12-08/native/nw-USDJPY.duka-G_MAIN-all",
    "gold-breakout-ql-a": "Gold Breakout QL Optimization 2026-12-03/native/nw-XAUUSD-PICK-all",
    "morning-momentum": "Twin Continuation Raw 2026-12-04/native/nw-USTEC-MOM-all",
    "relative-strength": "Relative Strength Raw 2026-12-05/native/nw-USTEC-MAIN-all",
    "nasdaq-efficiency-breakout": "Viewer Nasdaq Day Trade Raw 2026-12-08/native/nw-USTEC-EXIT-all",
    "noise-band-wide": "Noise Band Raw 2026-11-11/native/nw-USTEC-WIDE-all",
    "noise-area-paper": "Noise Area Paper Raw 2026-12-04/native/nw-USTEC-PAPER-all",
    "uk100-monday-dip": "FTSE Three Setup Raw 2026-10-27/native/nw-UK100-S2-max",
    "overnight-bias-orb": "Merge 1Step 60d Search 2026-11-10/native-web/nw-USTEC-overnight-bias-orb-5y",
    "vault-break": "Merge 1Step 60d Search 2026-11-10/native-web/nw-USTEC-vault-break-5y",
    "gold-band-wave": "Merge 1Step 60d Search 2026-11-10/native-web/nw-XAUUSD-gold-band-wave-5y",
}
RISK = {"usdjpy-gotobi": 0.5, "gold-breakout-ql-a": 1.0, "morning-momentum": 1.0, "relative-strength": 1.0, "nasdaq-efficiency-breakout": 1.0, "noise-band-wide": 1.0,
        "noise-area-paper": 1.0, "uk100-monday-dip": 0.75, "overnight-bias-orb": 1.0, "vault-break": 1.0, "gold-band-wave": 1.0}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, allow_nan=False), encoding="utf-8")


def iso(v) -> str:
    return str(v).replace(" ", "T")[:19]


def old_ledger(slug: str) -> list[dict]:
    path = HEALTH_ROOT / "ledger" / f"{slug}.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["trades"]


def side(v) -> str:
    v = str(v).lower()
    return {"buy": "Long", "long": "Long", "sell": "Short", "short": "Short"}.get(v, v)


R_SCALE = (0.75, 1.33)  # matched trades: sum |R new| / sum |R old| (2026-12-09: fresh $10k runs can round small gold lots up to the minimum)


def overlap(slug: str, new: list[dict], data_end_old: str = "") -> dict:
    ledger = old_ledger(slug)
    old = [t for t in ledger if t["open"] >= SYNC_FROM.isoformat()]
    new_r = {(t["open"][:16], side(t["side"])): t["r"] for t in new}
    pairs = [(t["r"], new_r[(t["open"][:16], side(t["side"]))]) for t in old if (t["open"][:16], side(t["side"])) in new_r]
    matched = len(pairs)
    last_old = max((t["close"] for t in ledger), default="")
    new_in = [t for t in new if t["close"] <= last_old]
    rate = matched / len(old) if old else None
    scale = (sum(abs(b) for _, b in pairs) / sum(abs(a) for a, _ in pairs)) if pairs and sum(abs(a) for a, _ in pairs) else None
    counts_ok = rate is not None and rate >= 0.90 and abs(len(new_in) - len(old)) <= max(2, 0.1 * len(old))
    scale_ok = scale is not None and R_SCALE[0] <= scale <= R_SCALE[1]
    ok = (counts_ok and scale_ok) or (not old and not new_in)
    reason = "" if ok else ("fewer than 90% of the old trades matched" if not counts_ok else f"R scale {scale:.2f} outside {R_SCALE[0]}-{R_SCALE[1]}")
    return {"old_trades": len(old), "new_trades_in_overlap": len(new_in), "matched": matched, "match_rate": None if rate is None else round(rate, 3),
            "r_scale": None if scale is None else round(scale, 3), "verified": bool(ok), "reason": reason}


def reverify() -> int:
    """Re-apply the current overlap rule to every saved sync result (no tester run)."""
    out = []
    for path in sorted((HEALTH_ROOT / "sync").glob("*.json")):
        if path.name.startswith("_"):
            continue
        d = json.loads(path.read_text(encoding="utf-8"))
        trades = d.get("trades") or d.get("unverified_trades") or []
        ov = overlap(d["slug"], trades)
        d.update(overlap=ov, trades=trades if ov["verified"] else [])
        d.pop("unverified_trades", None)
        if not ov["verified"]:
            d["unverified_trades"] = trades
        good, bad = HEALTH_ROOT / "sync" / f"{d['slug']}.json", HEALTH_ROOT / "sync" / f"{d['slug']}.UNVERIFIED.json"
        target, other = (good, bad) if ov["verified"] else (bad, good)
        save(target, d)
        other.unlink(missing_ok=True)
        out.append((d["slug"], ov["verified"], ov["matched"], ov["old_trades"], ov["r_scale"], ov["reason"]))
        print(f"{d['slug']:36s} {'OK ' if ov['verified'] else 'NO '} matched {ov['matched']}/{ov['old_trades']}  R scale {ov['r_scale']}  {ov['reason']}")
    return 0


def tester_busy() -> bool:
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name='terminal64.exe'\" | Select-Object -ExpandProperty ExecutablePath"],
                         capture_output=True, text=True).stdout
    return str(TESTER).lower() in out.lower()


def run_case(slug: str, end: date, start: date | None = None, name: str | None = None, keep: Path | None = None) -> tuple[list[dict], dict]:
    start = start or SYNC_FROM
    from app.mt5_evidence_jobs import _native_trades
    case = PKG / CASES[slug]
    ini = (case / "tester.ini").read_text(encoding="utf-8-sig")
    lines = dict(line.split("=", 1) for line in ini.splitlines() if "=" in line)
    expert_rel = lines["Expert"].strip()
    installed = TESTER.parent / "MQL5" / "Experts" / (expert_rel + ".ex5")
    study_ea = sorted((case.parents[1] / "EA").glob("*.ex5")) if (case.parents[1] / "EA").is_dir() else []
    run_meta = json.loads((case / "run.json").read_text(encoding="utf-8"))
    plan_web = case.parents[1] / "PLAN-web.json"
    if plan_web.is_file():  # research listings: install the exact EX5 named in the web plan (sha-checked) if the tester copy was removed
        plan = next(p for p in json.loads(plan_web.read_text(encoding="utf-8")) if p["key"] == slug and p["window"] == "5y")
        src = Path(plan["expert"])
        if sha(src) != plan["ex5_sha"]:
            raise RuntimeError("web-plan EX5 hash changed")
        known_plan = plan["ex5_sha"]
        if not installed.is_file() or sha(installed) != known_plan:
            installed.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, installed)
        study_ea = [src]
    if not installed.is_file():
        raise RuntimeError(f"installed EX5 missing: {installed}")
    ex5_sha = sha(installed)
    known = {sha(p) for p in study_ea}
    if run_meta.get("ex5_sha256") and run_meta["ex5_sha256"] != ex5_sha:
        raise RuntimeError("installed EX5 differs from the run record")
    if known and ex5_sha not in known:
        raise RuntimeError(f"installed EX5 {ex5_sha[:12]} is not one of the study EAs {[k[:12] for k in known]}")
    name = name or f"health-{slug}"
    set_src = next(case.glob("*.set"))
    tester_dir = TESTER.parent
    (tester_dir / "MQL5" / "Profiles" / "Tester").mkdir(parents=True, exist_ok=True)
    shutil.copy2(set_src, tester_dir / "MQL5" / "Profiles" / "Tester" / f"{name}.set")
    report_rel = f"reports\\calyx-health\\{name}.htm"
    (tester_dir / "reports" / "calyx-health").mkdir(parents=True, exist_ok=True)
    new_ini = []
    for line in ini.splitlines():
        k = line.split("=", 1)[0]
        if k == "FromDate":
            line = f"FromDate={start:%Y.%m.%d}"
        elif k == "ToDate":
            line = f"ToDate={end:%Y.%m.%d}"
        elif k == "Report":
            line = f"Report={report_rel}"
        elif k == "ExpertParameters":
            line = f"ExpertParameters={name}.set"
        elif k == "Visual":
            line = "Visual=0"
        new_ini.append(line)
    cfg = tester_dir / "config" / f"{name}.ini"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text("\r\n".join(new_ini) + "\r\n", encoding="utf-8-sig")
    report = tester_dir / "reports" / "calyx-health" / f"{name}.htm"
    report.unlink(missing_ok=True)
    t0 = time.time()
    subprocess.run(f'"{TESTER}" /portable /config:"{cfg}"', cwd=tester_dir, timeout=4 * 3600, creationflags=subprocess.CREATE_NO_WINDOW)
    if not report.is_file():
        raise RuntimeError("tester finished without a report")
    raw = _native_trades(report, name)
    rows = sorted(raw, key=lambda t: (str(t["close_time"]), str(t["open_time"])))
    from app.mt5_evidence_jobs import _native_metrics
    metrics = _native_metrics(report)
    balance = float(metrics.get("initial_balance") or 10_000)
    out = []
    for t in rows:
        out.append({"open": iso(t["open_time"]), "close": iso(t["close_time"]), "side": t.get("side"), "r": round(t["net_profit"] / (RISK[slug] / 100 * balance), 4)})
        balance += t["net_profit"]
    dest = (keep or HEALTH_ROOT / "sync-runs") / f"{name}.htm.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(gzip.compress(report.read_bytes()))
    if keep:  # research listing runs keep the raw native trades and metrics for the website cache builder
        (keep / f"{name}.trades.json").write_text(json.dumps(rows, default=str), encoding="utf-8")
        (keep / f"{name}.metrics.json").write_text(json.dumps(metrics, default=str), encoding="utf-8")
    meta = {"kind": "study-case", "case": CASES[slug], "ex5_sha256": ex5_sha, "set_sha256": sha(set_src), "model": lines.get("Model"),
            "report_sha256": sha(report), "history_quality": metrics.get("history_quality"), "elapsed_seconds": round(time.time() - t0, 1)}
    return out, meta


def run_product(slug: str, end: date) -> tuple[list[dict], dict]:
    from app.catalog import get_product
    from app.mt5_evidence_jobs import mt5_evidence_jobs, _native_metrics
    from app.trade_metrics import enrich_trades
    from tools.precompute_evidence_cache import recommended_mode, resolve_symbol
    from app.mt5_evidence_jobs import _native_trades
    product = get_product(slug)
    mode = recommended_mode(product)
    t0 = time.time()
    keep = {n: (mt5_evidence_jobs.output_root / slug / n).read_bytes() for n in ("latest.htm", "latest.json")
            if (mt5_evidence_jobs.output_root / slug / n).is_file()}   # tracked job snapshots: put them back after the sync run
    job = mt5_evidence_jobs.start(slug, mode, SYNC_FROM, end, resolve_symbol(product))
    while job["status"] in {"queued", "running"}:
        time.sleep(2)
        job = mt5_evidence_jobs.get(str(job["id"])) or job
    if job["status"] != "completed":
        raise RuntimeError(str(job.get("error") or "native run failed"))
    latest = mt5_evidence_jobs.output_root / slug / "latest.htm"
    raw = enrich_trades(_native_trades(latest, slug), slug)
    rows = sorted(raw, key=lambda t: (str(t["close_time"]), str(t["open_time"])))
    out = [{"open": iso(t["open_time"]), "close": iso(t["close_time"]), "side": t.get("side"), "r": round(float(t["estimated_r"]), 4)}
           for t in rows if t.get("estimated_r") is not None]
    metrics = _native_metrics(latest)
    dest = HEALTH_ROOT / "sync-runs" / f"health-{slug}.htm.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(gzip.compress(latest.read_bytes()))
    meta = {"kind": "store-evidence-job", "mode": mode, "report_sha256": sha(latest), "history_quality": metrics.get("history_quality"),
            "trades_without_r": len(rows) - len(out), "elapsed_seconds": round(time.time() - t0, 1)}
    latest.unlink(missing_ok=True)
    (latest.parent / "latest.json").unlink(missing_ok=True)
    for n, data in keep.items():
        (latest.parent / n).write_bytes(data)
    return out, meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", action="append")
    ap.add_argument("--end", type=date.fromisoformat, default=date.today())
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reverify", action="store_true", help="re-check saved results with the current rule; no tester run")
    args = ap.parse_args()
    if args.reverify:
        return reverify()
    board = json.loads((HEALTH_ROOT / "board.json").read_text(encoding="utf-8"))
    rows = [r for r in board["strategies"] if r.get("status") != "no-ledger"]
    if args.slug:
        rows = [r for r in rows if r["slug"] in set(args.slug)]
    if tester_busy():
        raise SystemExit("The isolated tester is already running; not starting a second run against it.")
    status_path = HEALTH_ROOT / "sync" / "_status.json"
    log = []
    for r in rows:
        slug = r["slug"]
        out_path = HEALTH_ROOT / "sync" / f"{slug}.json"
        if slug in SKIP:
            log.append({"slug": slug, "status": "skipped", "reason": SKIP[slug]}); save(status_path, log); continue
        if out_path.is_file() and not args.force:
            prev = json.loads(out_path.read_text(encoding="utf-8"))
            if prev.get("end") == args.end.isoformat():
                log.append({"slug": slug, "status": "kept"}); continue
        print(f"SYNC {slug} {SYNC_FROM} -> {args.end}", flush=True)
        try:
            trades, meta = run_case(slug, args.end) if slug in CASES else run_product(slug, args.end)
        except Exception as exc:  # recorded, never silently dropped
            print(f"  FAILED {exc}", flush=True)
            log.append({"slug": slug, "status": "failed", "error": str(exc)}); save(status_path, log); continue
        ov = overlap(slug, trades, (r.get("meta") or {}).get("data_end") or "")
        data_end = max([t["close"][:10] for t in trades], default=SYNC_FROM.isoformat())
        payload = {"slug": slug, "from": SYNC_FROM.isoformat(), "end": args.end.isoformat(), "data_end": data_end, "overlap": ov,
                   "source": f"Fresh native MT5 run {SYNC_FROM} to {args.end} ({meta.get('kind')}, {meta.get('history_quality')})",
                   "meta": meta, "generated_at": datetime.now(timezone.utc).isoformat(), "trades": trades if ov["verified"] else []}
        name = f"{slug}.json" if ov["verified"] else f"{slug}.UNVERIFIED.json"
        if not ov["verified"]:
            payload["unverified_trades"] = trades
            out_path.unlink(missing_ok=True)
        save(HEALTH_ROOT / "sync" / name, payload)
        print(f"  {len(trades)} trades, overlap {ov}", flush=True)
        log.append({"slug": slug, "status": "verified" if ov["verified"] else "unverified", "trades": len(trades), "overlap": ov})
        save(status_path, log)
    print("SYNC DONE", json.dumps({s: sum(1 for x in log if x["status"] == s) for s in {x["status"] for x in log}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
