#!/usr/bin/env bash
# Skill 6: OpenStack status. Read-only. Load your credentials first, for example:
#   source ~/devstack/openrc admin admin
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  have openstack || { note "missing tool: openstack"; return 0; }
  [ -n "${OS_AUTH_URL:-}" ] || { note "OpenStack: source your openrc file first"; return 0; }
  run openstack catalog list
  run openstack compute service list
  run openstack network agent list
  run openstack volume service list
  run openstack hypervisor list
  run openstack server list --all-projects
  run openstack image list
  run openstack network list
  run openstack quota show
}
report skill-06-openstack
