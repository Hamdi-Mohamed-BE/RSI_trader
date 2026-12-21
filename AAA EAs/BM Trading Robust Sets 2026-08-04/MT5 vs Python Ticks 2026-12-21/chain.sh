#!/bin/bash
# waits for the tick downloads, runs compare.py (RESULTS.json + REPORT.md), then puts the PC to sleep 10 minutes later (owner: "once done ... sleep pc").
T="/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/Research Data/Dukascopy Ticks"
until grep -q "^DONE XAUUSD" "$T/download_XAUUSD.log" 2>/dev/null && grep -q "^DONE USTEC" "$T/download_USTEC.log" 2>/dev/null && grep -q "^DONE USTEC" "$T/download_USTEC_late.log" 2>/dev/null && grep -q "^DONE DE30" "$T/download_DE30.log" 2>/dev/null; do sleep 120; done
echo "downloads done $(date)"
cd "/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/EA store"
uv run --with numpy python "../BM Trading Robust Sets 2026-08-04/MT5 vs Python Ticks 2026-12-21/compare.py" 2>&1 | tail -20
echo "compare done $(date)"; df -h /c | tail -1
sleep 600
powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', \$false, \$false)"
