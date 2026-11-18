#!/usr/bin/env bash
# Package 00 chain 6: extra runtime checks, after chain 5 (same display guard).
SCR=/tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/f0b6d928-ca70-428e-9fa6-906c34aa8b95/scratchpad
cd /home/danielschmid/dev/github/riff-racers || exit 99
export PATH="$PWD/build/scratch/bin:$PATH"
mkdir -p "$SCR/chain6"; STATUS="$SCR/chain6/status.txt"; : > "$STATUS"
until grep -q "CHAIN5 DONE" "$SCR/chain5/status.txt" 2>/dev/null; do sleep 30; done
sleep 20
DPMS=/sys/class/drm/card1-eDP-1/dpms
display_ok() { [ "$(cat $DPMS 2>/dev/null)" = "On" ] && ! pgrep -f '^/usr/libexec/kscreenlocker_greet' >/dev/null; }
wait_display() { local since=0; while true; do if display_ok; then [ $since -eq 0 ] && since=$(date +%s); [ $(( $(date +%s) - since )) -ge 10 ] && break; else since=0; fi; sleep 3; done; }
guarded() { local name="$1"; shift; local attempt code bad pid
  for attempt in 1 2 3; do wait_display
    echo "STEP $name attempt=$attempt start $(date +%s) display=ok" >> "$STATUS"
    "$@" > "$SCR/chain6/$name.log" 2>&1 & pid=$!; bad=0
    while kill -0 $pid 2>/dev/null; do display_ok || bad=1; sleep 2; done
    wait $pid; code=$?
    echo "STEP $name attempt=$attempt end $(date +%s) exit=$code display_bad=$bad" >> "$STATUS"
    [ $bad -eq 0 ] && return 0
    sleep 20
  done; echo "STEP $name BLOCKED" >> "$STATUS"; }
ENGINE="$PWD/build/engines/debug/combined/x86_64-linux/dmengine"
guarded finish-back-hazard xvfb-run -a -s '-screen 0 640x360x24' python3 "$SCR/finish_back_probe.py" "$ENGINE" hazard
sleep 15
guarded finish-back-control xvfb-run -a -s '-screen 0 640x360x24' python3 "$SCR/finish_back_probe.py" "$ENGINE" control
sleep 15
guarded settings-hud-smoke ./tools/defold settings-hud-smoke
echo "CHAIN6 DONE $(date +%s)" >> "$STATUS"
