#!/bin/bash
# one day: export, verdicts at the call, bot rules, scan alert, clean up
S=/work; d=$1; o=$S/flt/now/tmp_$d; r=$S/flt/now/res; mkdir -p $r; [ -s $r/$d.mon.jsonl ] && exit 0
U=/home/user/gematria-sports-bot/voltrak-steroids.user.js; cd $S
venv/bin/python -W ignore -I flt/now/exp.py $d $o || exit 1; usd=$(python3 -c "import json;print(json.load(open('$o/meta.json'))['solusd'])")
[ -s $r/$d.call.ok ] || { node --max-old-space-size=2500 flt/now/replay.mjs $o $usd $U 0 1 $r/$d.call.jsonl && echo ok > $r/$d.call.ok; }
node --max-old-space-size=2500 flt/now/bot.mjs $o $usd $U 0 1 $r/$d.bot.jsonl && node --max-old-space-size=2500 flt/now/monitor.mjs $o $usd $U 0 1 $r/$d.mon.tmp && mv $r/$d.mon.tmp $r/$d.mon.jsonl
rm -r $o
