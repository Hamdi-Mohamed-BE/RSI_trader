#!/bin/bash
# owner 2026-12-21 "sleep when done": sleeps the PC 10 minutes after this folder's chain.sh has finished
until grep -q "chain done" "/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/BM Trading Robust Sets 2026-08-04/Best 1-Step Add ATR Candle 2026-12-21/chain.log" 2>/dev/null; do sleep 60; done; sleep 600
powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', \$false, \$false)"
