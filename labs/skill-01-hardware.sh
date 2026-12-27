#!/usr/bin/env bash
# Skill 1: server hardware and BMC. Read-only.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

body() {
  run lscpu
  run lsblk -d -o NAME,SIZE,ROTA,TYPE,MODEL
  shell "lspci | grep -Ei 'ethernet|network|raid|sas|sata|nvme'"
  priv dmidecode -t system
  [ "$(id -u)" -eq 0 ] && shell "dmidecode -t memory | grep -E 'Size:|Type:|Speed:|Locator:' | head -40"
  shell "grep -H . /sys/devices/system/edac/mc/mc*/ce_count /sys/devices/system/edac/mc/mc*/ue_count"
  if have smartctl; then
    for d in $(lsblk -dno NAME,TYPE 2>/dev/null | awk '$2=="disk" && $1 !~ /^(vd|zram)/{print $1}'); do
      priv smartctl -i -H "/dev/$d"
    done
  else note "missing tool: smartctl"; fi
  # Local BMC on a physical server, or a remote / virtual BMC:
  #   BMC_HOST=... BMC_USER=... IPMI_PASSWORD=... ./skill-01-hardware.sh
  local ipmi=()
  if [ -n "${BMC_HOST:-}" ]; then ipmi=(-I lanplus -H "$BMC_HOST" -U "${BMC_USER:-admin}" -E); fi
  if [ -n "${BMC_HOST:-}" ] || ls /dev/ipmi* >/dev/null 2>&1; then
    priv ipmitool "${ipmi[@]}" chassis status
    priv ipmitool "${ipmi[@]}" sel list
    priv ipmitool "${ipmi[@]}" sensor
  else note "no BMC: set BMC_HOST (VirtualBMC works for a VM)"; fi
}
report skill-01-hardware
