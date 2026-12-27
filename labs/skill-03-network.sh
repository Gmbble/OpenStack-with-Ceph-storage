#!/usr/bin/env bash
# Skill 3: network. Read-only. Set TARGET=host to test reachability and MTU to a chosen host.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  run ip -br address
  run ip route
  run ip -s link
  run ss -tulpn
  shell "cat /etc/resolv.conf"
  shell "getent hosts example.com"
  local target="${TARGET:-}"
  if [ -z "$target" ] && have ip; then target="$(ip route | awk '/^default/{print $3; exit}')"; fi
  if [ -n "$target" ]; then
    printf '\nTarget for reachability and MTU tests: %s\n' "$target"
    run ping -c 2 -W 2 "$target"
    # 1472 bytes of data + 28 bytes of headers = a full 1500-byte packet that may not be fragmented
    run ping -c 2 -W 2 -M do -s 1472 "$target"
    # 8972 + 28 = 9000: only works when every device on the path uses jumbo frames
    run ping -c 2 -W 2 -M do -s 8972 "$target"
  else
    note "no default route: set TARGET=host for ping and MTU tests"
  fi
  run dig +short example.com
}
report skill-03-network
