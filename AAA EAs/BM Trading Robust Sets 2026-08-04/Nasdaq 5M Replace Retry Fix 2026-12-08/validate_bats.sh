#!/bin/bash
# -ValidateOnly on every maintained installer BAT (no MT5 changes). Run from the BM Trading Robust Sets folder.
skip='AVA EAS|Fix Python|before-mom|Update News|Create MT5|Setup Best 1-Step'
ls *.bat "_00 Live profiles"/*/*.bat 2>/dev/null | grep -Ev "$skip" | while read -r b; do
  out=$(timeout 600 cmd //c "\"$b\" -ValidateOnly" < /dev/null 2>&1); rc=$?
  echo "$rc | $b | $(echo "$out" | tr -d '\r' | grep -v '^\s*$' | tail -1 | cut -c1-110)"
done
