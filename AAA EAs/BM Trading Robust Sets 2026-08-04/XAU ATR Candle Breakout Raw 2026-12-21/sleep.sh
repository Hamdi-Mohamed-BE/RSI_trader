#!/bin/bash
# sleeps the PC 10 minutes after chain.sh has finished
L="/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/BM Trading Robust Sets 2026-08-04/XAU ATR Candle Breakout Raw 2026-12-21/chain.log"
until grep -q "chain done" "$L" 2>/dev/null; do sleep 60; done; sleep 600
powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', \$false, \$false)"
