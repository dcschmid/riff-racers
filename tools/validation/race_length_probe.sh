#!/usr/bin/env bash
# S5-14: the whole race-length matrix of tools/validation/race_length_probe.lua, one process per field race, in parallel.
#   tools/validation/race_length_probe.sh [OUTPUT_FILE] [JOBS]      (default: docs/engineering/gameplay-sprint-5/baseline/S5-14-race-length-probe.txt, 8 jobs)
set -u
cd "$(dirname "$0")/../.."
OUT=${1:-docs/engineering/gameplay-sprint-5/baseline/S5-14-race-length-probe.txt}
JOBS=${2:-8}
WORK=$(mktemp -d)
P="python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua"
{
  echo "special"
  # profile track race-seed weather-seed scenario [nostop]
  echo "race warm_up iron_chorus 731 11 stable_clear"
  echo "race warm_up razorline_riot 732 3 unstable"
  echo "race warm_up machine_reign 733 21 -"
  echo "race opening_act iron_chorus 731 11 stable_clear"
  echo "race opening_act razorline_riot 732 12 stable_clear"
  echo "race opening_act cathedral_of_ash 733 5 -"
  echo "race opening_act machine_reign 734 8 wet_day"
  echo "race headliner iron_chorus 731 11 stable_clear"
  echo "race headliner cathedral_of_ash 732 5 -"
  echo "race headliner razorline_riot 733 14 stable_clear"
  echo "race encore iron_chorus 731 11 stable_clear"
  echo "race encore machine_reign 732 42 -"
  echo "race encore iron_chorus 731 11 stable_clear nostop"
  echo "race legendary_set iron_chorus 731 11 stable_clear"
  echo "race legendary_set razorline_riot 732 99 rain_front"
  echo "race legendary_set iron_chorus 731 11 stable_clear nostop"
} > "$WORK/jobs"
N=$(wc -l < "$WORK/jobs")
nl -ba -w1 -s' ' "$WORK/jobs" | xargs -P "$JOBS" -L1 bash -c 'n=$0; '"$P"' "$@" > '"$WORK"'/out.$n 2>&1'
{
  $P matrix | grep '^RL'
  $P code | grep '^RL'
  for i in $(seq 1 "$N"); do grep -h '^RL' "$WORK/out.$i"; grep -hv '^RL' "$WORK/out.$i" | grep -i 'fail\|error' | sed 's/^/RL-ERROR /'; done
} > "$OUT"
rm -rf "$WORK"
echo "written $OUT"
