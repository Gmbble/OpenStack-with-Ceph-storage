#!/usr/bin/env bash
# Skill 2: Linux, services and logs. Read-only.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  run uname -a
  run uptime
  run systemctl --failed --no-pager
  shell "systemctl list-units --type=service --state=running --no-pager | head -25"
  run systemd-analyze
  shell "systemd-analyze blame 2>/dev/null | head -10"
  shell "journalctl -p err -b --no-pager 2>/dev/null | tail -20"
  shell "dmesg -T 2>/dev/null | grep -Ei 'oom|out of memory|i/o error|ata[0-9]+.*error' | tail -10 || true"
  run timedatectl
  run chronyc tracking
  run getenforce
  priv ausearch -m avc -ts recent
  shell "ps aux --sort=-%mem | head -6"
  shell "free -h"
  run df -i
}
report skill-02-linux
