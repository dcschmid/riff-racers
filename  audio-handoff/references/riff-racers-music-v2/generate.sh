#!/usr/bin/env bash
# Drop this folder into ~/dev/github/game-audio-forge/riff-racers-music-v2/
# Example: PREVIEW=1 TAKES=2 bash riff-racers-music-v2/generate.sh race
set -euo pipefail
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"
CATALOG="$DIR/riff_racers_ace_step_v2.json"
GAF="$ROOT/scripts/gaf"
MODE="${1:-race}"
PREVIEW="${PREVIEW:-0}"
TAKES="${TAKES:-1}"
ONLY="${ONLY:-}"
DURATION="${DURATION:-}"
DRY_RUN="${DRY_RUN:-0}"
case "$MODE" in race|last_lap|ui|all) ;; *) echo "Use: $0 [race|last_lap|ui|all]" >&2; exit 2 ;; esac
for name in PREVIEW DRY_RUN; do
  [[ "${!name}" == 0 || "${!name}" == 1 ]] || { echo "$name must be 0 or 1" >&2; exit 2; }
done
[[ "$TAKES" =~ ^[1-9][0-9]*$ ]] || { echo 'TAKES must be a positive integer' >&2; exit 2; }
[[ -z "$DURATION" || "$DURATION" =~ ^[1-9][0-9]*$ ]] || { echo 'DURATION must be a positive integer' >&2; exit 2; }
command -v jq >/dev/null || { echo 'jq is required (GAF also needs jq)' >&2; exit 1; }
[[ -f "$CATALOG" ]] || { echo "Catalog missing: $CATALOG" >&2; exit 1; }
[[ -f "$GAF" ]] || { echo "GAF not found: $GAF (place this folder in your game-audio-forge repo root)" >&2; exit 1; }
if [[ "$DRY_RUN" != 1 ]]; then
  # Normal, documented GAF environment, only for generation.
  source "$ROOT/scripts/gaf-env"
fi
cd "$ROOT"
selected=0
while IFS= read -r cue; do
  id="$(jq -r '.id' <<<"$cue")"
  caption="$(jq -r '.caption' <<<"$cue")"
  target_duration="$(jq -r '.duration_seconds' <<<"$cue")"
  base_seed="$(jq -r '.seed' <<<"$cue")"
  if [[ -n "$DURATION" ]]; then target_duration="$DURATION"; fi
  if [[ "$PREVIEW" == 1 && "$target_duration" -gt 45 ]]; then target_duration=45; fi
  ((selected+=1))
  for ((take=0; take<TAKES; take++)); do
    seed=$((base_seed+take))
    printf '\n[%s] take %d/%d | %ds | seed %d\n' "$id" "$((take+1))" "$TAKES" "$target_duration" "$seed"
    if [[ "$DRY_RUN" == 1 ]]; then
      printf '%q ' bash "$GAF" music "$caption" --duration "$target_duration" --seed "$seed"
      printf '\n'
    else
      bash "$GAF" music "$caption" --duration "$target_duration" --seed "$seed"
    fi
  done
done < <(jq -c --arg mode "$MODE" --arg only "$ONLY" '.cues[] | select(($mode=="all" or .group==$mode) and ($only=="" or .id==$only or .track==$only))' "$CATALOG")
if [[ "$selected" -eq 0 ]]; then echo "No matching cues for mode=$MODE ONLY=$ONLY" >&2; exit 2; fi
echo "Done. Master outputs: $ROOT/output/music (with .meta.json sidecars). Nothing was integrated into the game."
