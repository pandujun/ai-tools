#!/usr/bin/env bash
# Human-in-the-loop reproduction loop.
# Copy this file, edit the steps below, and run it.
# The agent runs the script; the user follows prompts in their terminal.
#
# `read -r -p` needs a foreground TTY. An agent running unattended cannot drive
# those prompts: run this script in the user's terminal, or use the file
# handshake (HITL_MODE=file) to write the steps to a request file and read
# KEY=VALUE answers back from a response file. When stdin is not a TTY the
# script switches to file mode by itself and prints the steps for the user.
#
# Usage:
#   BASE_URL=https://<host>:<port> bash hitl-loop.template.sh
#   HITL_MODE=file HITL_REQUEST=hitl-request.txt HITL_RESPONSE=hitl-response.txt \
#     BASE_URL=https://<host>:<port> bash hitl-loop.template.sh
#
# Two helpers:
#   step "<instruction>"          → show instruction, wait for Enter
#   capture VAR "<question>"      → show question, read response into VAR
#
# At the end, captured values are printed as KEY=VALUE for the agent to parse.
#
# `capture` prints its value back to the terminal, where the agent reads it,
# so capture observations, and leave signing in to the user as a `step`.
# Redact secrets before pasting answers.

set -euo pipefail

# --- configure (example placeholders; override via env) -------------------
BASE_URL="${BASE_URL:-http://127.0.0.1:8080}"
HEALTH_PATH="${HEALTH_PATH:-/actuator/health}"
# --------------------------------------------------------------------------

HITL_MODE="${HITL_MODE:-tty}"
HITL_REQUEST="${HITL_REQUEST:-hitl-request.txt}"
HITL_RESPONSE="${HITL_RESPONSE:-hitl-response.txt}"

if [[ "$HITL_MODE" == "tty" && ! -t 0 ]]; then
  printf 'HITL: no foreground TTY for read -r -p; switching to file handshake.\n' >&2
  HITL_MODE=file
fi

if [[ "$HITL_MODE" == "file" ]]; then
  : > "$HITL_REQUEST"
fi

step() {
  if [[ "$HITL_MODE" == "file" ]]; then
    printf 'STEP: %s\n' "$1" >> "$HITL_REQUEST"
    return 0
  fi
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _
}

capture() {
  local var="$1" question="$2" answer=""
  if [[ "$HITL_MODE" == "file" ]]; then
    printf 'CAPTURE %s: %s\n' "$var" "$question" >> "$HITL_REQUEST"
    if [[ -f "$HITL_RESPONSE" ]]; then
      answer="$(grep -m1 "^${var}=" "$HITL_RESPONSE" | cut -d= -f2- || true)"
    fi
    printf -v "$var" '%s' "$answer"
    return 0
  fi
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
}

probe() {
  local url="$1" code
  # curl still prints %{http_code} (e.g. 000) on a connection failure; append the
  # fallback only when curl produced nothing at all.
  code="$(curl -sS -o /dev/null -w '%{http_code}' "$url" 2>/dev/null || true)"
  printf '%s' "${code:-000}"
}

# --- edit below ---------------------------------------------------------
# Example: HTTP/Actuator loop. If the loop is UI-driven instead, replace the
# step/capture text with the user's clicks — take the URL and control names
# from the project, do not hard-code them here.

step "Start the service under test (or make sure it is running) and prepare the failing scenario. Base URL: ${BASE_URL}"

PROBE_STATUS="$(probe "${BASE_URL}${HEALTH_PATH}")"
printf '\n>>> GET %s -> HTTP %s\n' "${BASE_URL}${HEALTH_PATH}" "$PROBE_STATUS"

capture ERRORED "Did the scenario fail? (y/n)"

capture ERROR_MSG "Paste the error message, HTTP status, or response body (or 'none'):"

# --- edit above ---------------------------------------------------------

if [[ "$HITL_MODE" == "file" && ( -z "$ERRORED" || -z "$ERROR_MSG" ) ]]; then
  printf '\nHITL request written to %s\n' "$HITL_REQUEST"
  printf 'Fill in KEY=VALUE answers in %s, then re-run this script:\n\n' "$HITL_RESPONSE"
  cat "$HITL_REQUEST"
  exit 3
fi

printf '\n--- Captured ---\n'
printf 'PROBE_STATUS=%s\n' "$PROBE_STATUS"
printf 'ERRORED=%s\n' "$ERRORED"
printf 'ERROR_MSG=%s\n' "$ERROR_MSG"
