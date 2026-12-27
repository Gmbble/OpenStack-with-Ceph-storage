#!/usr/bin/env bash
# Skill 10: sizing. Runs the capacity calculator for three cases. No server is needed.
# Run it from the full repository (it uses ../design/capacity.py).
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

CALC="$LAB_DIR/../design/capacity.py"

body() {
  [ -f "$CALC" ] || { note "design/capacity.py not found: run from the full repository"; return 0; }
  printf '\n### Case 1: 1000 VMs, 500 TB today, 3 years of 25%% growth (documented design)\n'
  run python3 "$CALC"
  printf '\n### Case 2: small cloud, 50 VMs, 20 TB, 1 year\n'
  run python3 "$CALC" --vms 50 --vcpu-per-vm 4 --ram-gb-per-vm 16 --usable-tb 20 \
      --threads-per-node 64 --reserved-threads 8 --ram-gb-per-node 512 --reserved-ram-gb 32 \
      --osd-tb 7.68 --osds-per-node 8 --years 1
  printf '\n### Case 3: case 1 planned at 85%% fill (no rebuild margin)\n'
  run python3 "$CALC" --target-fill 0.85
}
report skill-10-sizing
