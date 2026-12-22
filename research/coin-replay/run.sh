#!/bin/bash
# Replays every coin of the three periods through the userscript's own code. Run it in the data folder (bin, bin_sep, bin_oct).
# usage: run.sh <script.user.js> <tag>       then: python table.py <tag>; python tested.py <tag>; python verdicts.py <tag>
#        run.sh <script.user.js> bot         then: python botstat.py
#        run.sh <script.user.js> mon         then: python monstat.py
H=$(cd "$(dirname "$0")" && pwd); S=$(realpath "$1"); T=$2; N=4
for spec in "bin 103" "bin_sep 97.43" "bin_oct 121.23"; do      # folder, SOL price in dollars in that period
  set -- $spec
  for ((p = 0; p < N; p++)); do
    if [ "$T" = bot ]; then node --max-old-space-size=3300 "$H/bot.mjs" "$1" "$2" "$S" $p $N "$1/bot-$p.jsonl" &
    elif [ "$T" = mon ]; then node --max-old-space-size=3300 "$H/monitor.mjs" "$1" "$2" "$S" $p $N "$1/mon-$p.jsonl" &
    else node --max-old-space-size=3300 "$H/replay.mjs" "$1" "$2" "$S" $p $N "$1/r2-$T-$p.jsonl" & fi
  done
  wait; echo "$1 done"
done
