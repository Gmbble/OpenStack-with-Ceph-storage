#!/usr/bin/env bash
# Skill 8: automation. Runs the demo playbook, which only touches /tmp/lab-ansible.
# The second run must report changed=0: that is idempotence.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  run git --version
  shell "cd '$LAB_DIR/..' && git log --oneline | head -5"
  have ansible-playbook || { note "missing tool: ansible-playbook"; return 0; }
  run ansible --version
  local inv="$LAB_DIR/ansible/inventory.ini" pb="$LAB_DIR/ansible/site.yml"
  rm -rf /tmp/lab-ansible
  run ansible-inventory -i "$inv" --list
  run ansible-playbook -i "$inv" "$pb" --syntax-check
  run ansible-playbook -i "$inv" "$pb" --check --diff
  run ansible-playbook -i "$inv" "$pb"
  run ansible-playbook -i "$inv" "$pb"
}
report skill-08-automation
