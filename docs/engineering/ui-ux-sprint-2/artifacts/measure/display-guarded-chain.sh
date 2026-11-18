#!/usr/bin/env bash
# Package 00 chain 5: measurement and probe retries that are only valid while the desktop display is ON and UNLOCKED.
# Reason (observed 22:38, SMOKE engine.log RR_PERF fps=1.00 per window, DRM card1-eDP-1 dpms=Off, kscreenlocker_greet running): while the laptop
# screen is off/locked, KWin throttles the frame callbacks of the nested Xwayland game windows to 1 per second. Everything timed then is invalid.
# A step runs only after the display has been ON and UNLOCKED for 10 s, is sampled every 2 s while it runs, and is repeated (max 4 attempts)
# when the display was not OK at any sample. The desktop lock is NOT inhibited on purpose (security): the chain waits for the user instead.
SCR=/tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/f0b6d928-ca70-428e-9fa6-906c34aa8b95/scratchpad
cd /home/danielschmid/dev/github/riff-racers || exit 99
export PATH="$PWD/build/scratch/bin:$PATH"
OUT=build/ui-baseline-pkg00
mkdir -p "$OUT" "$SCR/chain5"
STATUS="$SCR/chain5/status.txt"; : > "$STATUS"
DPMS=/sys/class/drm/card1-eDP-1/dpms
display_ok() { [ "$(cat $DPMS 2>/dev/null)" = "On" ] && ! pgrep -f '^/usr/libexec/kscreenlocker_greet' >/dev/null; }
wait_display() {
  local since=0 waited=0
  while true; do
    if display_ok; then
      [ $since -eq 0 ] && since=$(date +%s)
      [ $(( $(date +%s) - since )) -ge 10 ] && break
    else
      since=0; waited=1
    fi
    sleep 3
  done
  [ $waited -eq 1 ] && echo "WAIT display became OK again at $(date +%s)" >> "$STATUS"
}
guarded() {            # guarded NAME cmd... : runs cmd with log chain5/NAME.log
  local name="$1"; shift
  local attempt code bad pid
  for attempt in 1 2 3 4; do
    wait_display
    echo "STEP $name attempt=$attempt start $(date +%s) display=ok" >> "$STATUS"
    "$@" > "$SCR/chain5/$name.log" 2>&1 &
    pid=$!
    bad=0
    while kill -0 $pid 2>/dev/null; do display_ok || bad=1; sleep 2; done
    wait $pid; code=$?
    echo "STEP $name attempt=$attempt end $(date +%s) exit=$code display_bad=$bad" >> "$STATUS"
    [ $bad -eq 0 ] && return 0
    echo "STEP $name attempt=$attempt INVALID (display off or locked during the run)" >> "$STATUS"
    sleep 20
  done
  echo "STEP $name BLOCKED after 4 invalid attempts" >> "$STATUS"
}
perf() { python3 "$SCR/ui_baseline.py" "$@" --out "$OUT"; }
guarded SMOKE-b perf menu --size 1280x800 --name SMOKE-b --dwell 4 --reps 1
if ! grep -q "STEP SMOKE-b attempt=[0-9]* end [0-9]* exit=0 display_bad=0" "$STATUS"; then echo "SMOKE not clean - chain 5 stopped $(date +%s)" >> "$STATUS"; exit 1; fi
sleep 10
S="sleep 10"
# 1. the performance baseline first
for sz in 1280x800 1280x720 1920x1080; do guarded R-iron-$sz-a perf race --size $sz --track iron_chorus --name R-iron-$sz-a; $S; done
guarded M-1280x800-a perf menu --size 1280x800 --name M-1280x800-a; $S
# 2. retries of the probes that failed in chain 1 (and whose images are needed)
for sz in 1280x800 1280x720 1920x1080; do guarded select-$sz ./tools/defold select-shots --sizes $sz; $S; done
guarded results-1280x800 ./tools/defold results-shots --sizes 1280x800; $S
for sz in 1280x800 1280x720 1920x1080; do guarded shell-$sz ./tools/defold shell-shots --sizes $sz; $S; done
for sz in 1280x800 1280x720 1920x1080; do guarded coop-$sz ./tools/defold coop-shots --sizes $sz; $S; done
for sz in 1280x800 1280x720 1920x1080; do guarded show-$sz env RIFF_SHOW_EVIDENCE="$PWD/build/evidence/show-review" ./tools/defold show-review --sizes $sz; $S; done
# 3. image sets whose chain-1 pictures contain identical frames under different names (stale frames)
for sz in 1280x800 1280x720 1920x1080; do guarded setup-$sz ./tools/defold setup-shots --sizes $sz; $S; done
for sz in 1280x800 1280x720 1920x1080; do guarded title-$sz ./tools/defold title-shots --sizes $sz; $S; done
guarded results-other ./tools/defold results-shots --sizes 1280x720,1920x1080 --cases gold; $S
for sz in 1280x800 1280x720 1920x1080; do guarded hud-$sz ./tools/defold hud-shots --sizes $sz --cases live,preview; $S; done
guarded pit-1280x800 ./tools/defold pit-shots --sizes 1280x800; $S
for sz in 1280x720 1920x1080; do guarded M-$sz-a perf menu --size $sz --name M-$sz-a; $S; done
# 4. replicates and the other tracks
guarded R-iron-1280x800-b perf race --size 1280x800 --track iron_chorus --name R-iron-1280x800-b; $S
guarded R-iron-1280x720-b perf race --size 1280x720 --track iron_chorus --name R-iron-1280x720-b; $S
guarded R-iron-1280x800-c perf race --size 1280x800 --track iron_chorus --name R-iron-1280x800-c; $S
guarded M-1280x800-b perf menu --size 1280x800 --name M-1280x800-b; $S
for t in frostfire_run cathedral_of_ash machine_reign razorline_riot; do guarded R-$t-1280x800 perf race --size 1280x800 --track $t --name R-$t-1280x800; $S; done
echo "CHAIN5 DONE $(date +%s)" >> "$STATUS"
