#!/usr/bin/env bash
# Skill 5: Ceph health and capacity. Read-only. Run on a node with the admin keyring.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  have ceph || { note "missing tool: ceph"; return 0; }
  run ceph -s
  run ceph health detail
  run ceph mon stat
  run ceph osd tree
  run ceph osd df
  run ceph df
  run ceph osd pool ls detail
  run ceph pg stat
  shell "ceph osd dump | grep -E '^(full|backfillfull|nearfull)_ratio'"
  run ceph config get mon mon_osd_down_out_interval
  run ceph config get mon mon_clock_drift_allowed
  run ceph orch ps
}
report skill-05-ceph
