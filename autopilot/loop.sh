#!/usr/bin/env bash
# Runs INSIDE the builder container. Builds docs/plan.md phase by phase with Claude Code.
set -uo pipefail
cd /workspace

PLAN=docs/plan.md
LOGS=autopilot/logs
mkdir -p "$LOGS"
MAX_TURNS=${MAX_TURNS:-300}
PHASE_TIMEOUT=${PHASE_TIMEOUT:-4h}
MAX_CONTINUES=${MAX_CONTINUES:-4}
MAX_FIX_ATTEMPTS=${MAX_FIX_ATTEMPTS:-3}
RATE_LIMIT_SLEEP_MIN=${RATE_LIMIT_SLEEP_MIN:-30}
STEP_MODE=${STEP_MODE:-0}
MODEL_ARGS=()
[[ -n "${CLAUDE_MODEL:-}" ]] && MODEL_ARGS=(--model "$CLAUDE_MODEL")

log() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOGS/loop.log"; }
next_phase() { grep -m1 -oP '^- \[ \] \*\*Phase \K[0-9]+' "$PLAN"; }
phase_title() { grep -m1 -oP "^- \[[ x]\] \*\*Phase $1 — \K[^*]+" "$PLAN"; }
phase_done() { grep -qP "^- \[x\] \*\*Phase $1 " "$PLAN"; }

blocked() {
  log "BLOCKED: $*"
  [[ -f autopilot/BLOCKED.md ]] || printf '# Blocked (written by loop.sh)\n\n%s\n\nSee autopilot/logs/.\n' "$*" > autopilot/BLOCKED.md
  exit 2
}

# Short live progress in the terminal: Claude's messages and each tool it uses (full detail stays in the .jsonl).
live_view() {
  jq -R --unbuffered -r '
    fromjson? | select(.type == "assistant") | .message.content[]? |
    if .type == "tool_use" then
      "  → \(.name) \((.input.command // .input.file_path // .input.description // .input.pattern // "") | tostring | gsub("\n"; " ") | .[0:110])"
    elif .type == "text" and (.text | length) > 0 then
      "  💬 \(.text | gsub("\n"; " ") | .[0:160])"
    else empty end'
}

# run_claude <log-name> <continue:0|1> <prompt>
run_claude() {
  local name=$1 cont=$2 prompt=$3 out="$LOGS/$1.jsonl" err="$LOGS/$1.err" waits=0
  while true; do
    local args=(-p "$prompt" --dangerously-skip-permissions --max-turns "$MAX_TURNS" --output-format stream-json --verbose "${MODEL_ARGS[@]}")
    [[ "$cont" == 1 ]] && args=(-c "${args[@]}")
    log "claude: $name"
    timeout "$PHASE_TIMEOUT" claude "${args[@]}" 2>"$err" | tee "$out" | live_view
    local code=${PIPESTATUS[0]}
    # Ignore informational rate_limit_event lines with "status":"allowed" — only real refusals count.
    if tail -n 5 "$out" "$err" 2>/dev/null | grep -v '"status":"allowed"' | grep -Eqi 'usage limit|rate.?limit|overloaded|"status":429'; then
      waits=$((waits + 1))
      log "usage/rate limit hit — sleeping ${RATE_LIMIT_SLEEP_MIN}m (wait $waits)"
      sleep "$((RATE_LIMIT_SLEEP_MIN * 60))"
      cont=1
      prompt="You were interrupted by a usage limit. Continue exactly where you left off, with the same rules."
      out="$LOGS/$1-resume$waits.jsonl"; err="$LOGS/$1-resume$waits.err"
      continue
    fi
    if tail -n 5 "$out" "$err" 2>/dev/null | grep -Eqi 'authentication_error|"api_error_status":40[13]|Failed to authenticate|Invalid API key'; then
      log "AUTH FAILED — Claude could not sign in (see $err / $out). Fix CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY in autopilot/.env, then run again."
      exit 3
    fi
    [[ $code -eq 124 ]] && log "claude run timed out after $PHASE_TIMEOUT"
    jq -r 'select(.type=="result") | "result: \(.subtype) turns=\(.num_turns) cost=$\(.total_cost_usd // "n/a")"' "$out" 2>/dev/null | tee -a "$LOGS/loop.log"
    return 0
  done
}

# Uncommitted work outside the autopilot's own run state = a phase was interrupted.
has_wip() { [[ -n "$(git status --porcelain -- . ':!autopilot/logs' ':!autopilot/STOP' ':!autopilot/BLOCKED.md')" ]]; }
last_ticked() { grep -oP '^- \[x\] \*\*Phase \K[0-9]+' "$PLAN" | tail -n1; }
committed() { git log --format=%s | grep -q "^Phase $1: "; }

# verify (with fix rounds) and commit a ticked phase
finish_phase() {
  local N=$1 TITLE=$2 TS=$3 fixes=0
  until autopilot/verify.sh >"$LOGS/verify-latest.log" 2>&1; do
    cp "$LOGS/verify-latest.log" "$LOGS/verify-phase-$N-$TS-fail$fixes.log"
    fixes=$((fixes + 1))
    (( fixes > MAX_FIX_ATTEMPTS )) && blocked "Phase $N: verify still red after $MAX_FIX_ATTEMPTS fix rounds (autopilot/logs/verify-latest.log)."
    log "verify red — fix round $fixes"
    run_claude "fix-$N-$TS-$fixes" 0 "/fix-red $N"
  done
  log "verify green"

  git add -A
  if git diff --cached --quiet; then
    log "nothing to commit for phase $N"
  else
    git commit -qm "Phase $N: $TITLE" && log "committed: Phase $N: $TITLE"
  fi
}

while true; do
  [[ -f autopilot/STOP ]] && { log "STOP file found — stopping."; exit 0; }
  [[ -f autopilot/BLOCKED.md ]] && { log "autopilot/BLOCKED.md exists — fix it, delete it, run again."; exit 2; }

  # Resume case 1: a phase was ticked but the run stopped before verify/commit finished.
  L=$(last_ticked)
  if [[ -n "$L" ]] && has_wip && ! committed "$L"; then
    TS=$(date -u +%Y%m%d-%H%M%S)
    log "=== Resuming Phase $L — ticked but not committed: verifying and committing ==="
    finish_phase "$L" "$(phase_title "$L")" "$TS"
    continue
  fi

  N=$(next_phase)
  [[ -z "$N" ]] && { log "All phases done. Next: follow docs/deployment.md on your VPS."; exit 0; }
  TITLE=$(phase_title "$N")
  TS=$(date -u +%Y%m%d-%H%M%S)

  # Resume case 2: the phase was interrupted part-way — continue from the files on disk.
  if has_wip; then
    log "=== Phase $N — $TITLE (resuming interrupted work) ==="
    run_claude "phase-$N-$TS-resume" 0 "/build-phase $N — RESUMING: an earlier run of this phase was interrupted. Its uncommitted work is on disk (see git status / git diff HEAD). Do not start over: check what already exists against the phase's acceptance items, keep what is good, finish the rest, run autopilot/verify.sh, and tick it only when everything is met."
  else
    log "=== Phase $N — $TITLE ==="
    run_claude "phase-$N-$TS" 0 "/build-phase $N"
  fi

  tries=0
  until phase_done "$N"; do
    [[ -f autopilot/BLOCKED.md ]] && blocked "Phase $N: agent wrote BLOCKED.md"
    tries=$((tries + 1))
    (( tries > MAX_CONTINUES )) && blocked "Phase $N not finished after $MAX_CONTINUES continue runs."
    run_claude "phase-$N-$TS-cont$tries" 1 "Phase $N is not finished yet (its checkbox in docs/plan.md is unticked). Continue it with the same rules as /build-phase $N: check what is left against its acceptance items, finish it, run autopilot/verify.sh, and tick it only when everything is met."
  done

  finish_phase "$N" "$TITLE" "$TS"

  [[ "$STEP_MODE" == 1 ]] && { log "STEP_MODE — stopping after phase $N. Review, then run autopilot/run.sh again."; exit 0; }
done
