#!/usr/bin/env bash
# Skill 5: Ceph as OpenStack storage. Read-only. Needs a Ceph admin node.
# Keys are filtered out of the output on purpose: never commit cephx keys.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  have ceph || { note "missing tool: ceph"; return 0; }
  run ceph osd pool ls detail
  shell "ceph auth ls 2>/dev/null | grep -v 'key:' | grep -E -A4 '^client\.(glance|cinder|nova|cinder-backup)'"
  for pool in images volumes vms backups; do
    printf '\n--- pool: %s ---\n' "$pool"
    shell "rbd -p $pool ls | head -10"
    shell "rbd du -p $pool | tail -5"
  done
}
report skill-05-ceph-openstack
