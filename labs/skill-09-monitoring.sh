#!/usr/bin/env bash
# Skill 9: monitoring and health. Read-only.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  run uptime
  shell "nproc"
  run vmstat 5 12
  shell "free -h"
  run df -h
  run systemctl --failed --no-pager
  shell "journalctl -p err --since '1 hour ago' --no-pager 2>/dev/null | tail -15"
  run ss -s
  run chronyc sources
  shell "curl -fsS -m 2 localhost:9100/metrics 2>/dev/null | grep -E '^node_(load1|memory_MemAvailable_bytes) '"
  shell "curl -fsS -m 2 localhost:9090/-/ready 2>/dev/null"
  shell "ip -br address | grep -E '${VIP:-192\.168\.122\.250}'"
}
report skill-09-monitoring
