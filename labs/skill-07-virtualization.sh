#!/usr/bin/env bash
# Skill 7: virtualization and containers. Read-only.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  shell "lscpu | grep -Ei 'virtualization|hypervisor'"
  shell "ls -l /dev/kvm"
  shell "lsmod | grep kvm"
  run virsh nodeinfo
  run virsh list --all
  shell "kubectl get nodes,pods -A | head -20"
}
report skill-07-virtualization
