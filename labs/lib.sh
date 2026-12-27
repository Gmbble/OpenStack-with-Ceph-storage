#!/usr/bin/env bash
# Shared helpers for the lab scripts. The collectors only READ the system.
# Reports hold only the data that was really collected. Anything that could not be
# collected is listed in labs/collect.log (not committed), with the reason.

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${OUT_DIR:-$LAB_DIR/results/$(hostname -s)}"
LOG="${LOG:-$LAB_DIR/collect.log}"

have() { command -v "$1" >/dev/null 2>&1; }
note() { printf '%s\n' "$*" >>"$LOG"; }
emit() { printf '\n$ %s\n%s\n' "$1" "$2"; : >"$OUT_DIR/.data"; }

# run CMD ARGS...  adds the command and its output to the report
run() {
  have "$1" || { note "missing tool: $1"; return 0; }
  local out rc=0
  out="$("$@" 2>&1)" || rc=$?
  if [ -n "$out" ]; then emit "$*" "$out"; else note "no output (exit $rc): $*"; fi
}

# shell 'PIPELINE'  same, for pipelines; an empty result adds nothing
shell() {
  local out
  out="$(bash -c "$1" 2>/dev/null)" || true
  if [ -n "$out" ]; then emit "$1" "$out"; else note "no output: $1"; fi
}

# priv CMD ARGS...  like run, with root rights
priv() {
  have "$1" || { note "missing tool: $1"; return 0; }
  if [ "$(id -u)" -eq 0 ]; then run "$@"
  elif have sudo && sudo -n true 2>/dev/null; then run sudo "$@"
  else note "needs root: $*"; fi
}

header() {
  printf '# %s\n# host: %s | date: %s | kernel: %s\n' \
    "$1" "$(hostname)" "$(date -Is)" "$(uname -r)"
}

# report NAME  runs "body" and saves the report only if something was collected
report() {
  local name="$1" tmp
  mkdir -p "$OUT_DIR"; rm -f "$OUT_DIR/.data"; tmp="$(mktemp)"
  { header "$name"; body; } >"$tmp"
  if [ -e "$OUT_DIR/.data" ]; then
    cp "$tmp" "$OUT_DIR/$name.txt"; cat "$tmp"
    printf '\nSaved: %s\n' "$OUT_DIR/$name.txt"
  else
    note "nothing to report: $name"
  fi
  rm -f "$tmp" "$OUT_DIR/.data"
}
