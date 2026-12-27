#!/usr/bin/env bash
# Installs the tools used by the lab scripts and drills. Run once on a lab VM.
# Fedora / RHEL family (dnf) or Debian / Ubuntu (apt). Needs sudo and network access.
set -u
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO="sudo"

if command -v dnf >/dev/null; then
  PKGS="pciutils dmidecode smartmontools ipmitool sysstat procps-ng psmisc lsof fio iperf3 tcpdump
        bind-utils iproute iputils openssl lvm2 mdadm chrony audit policycoreutils-python-utils nginx
        ansible-core git python3 curl stress-ng memtester ceph-common python3-openstackclient
        qemu-kvm libvirt virt-install kubernetes-client node-exporter golang-github-prometheus"
  install() { $SUDO dnf install -y "$1"; }
elif command -v apt-get >/dev/null; then
  $SUDO apt-get update
  PKGS="pciutils dmidecode smartmontools ipmitool sysstat procps psmisc lsof fio iperf3 tcpdump
        dnsutils iproute2 iputils-ping openssl lvm2 mdadm chrony auditd nginx
        ansible git python3 curl stress-ng memtester ceph-common python3-openstackclient
        qemu-kvm libvirt-daemon-system libvirt-clients virtinst prometheus-node-exporter prometheus"
  install() { $SUDO apt-get install -y "$1"; }
else
  echo "Unsupported system: need dnf or apt-get." >&2; exit 1
fi

failed=""
for p in $PKGS; do install "$p" || failed="$failed $p"; done
$SUDO systemctl enable --now chronyd 2>/dev/null || $SUDO systemctl enable --now chrony 2>/dev/null || true
if [ -n "$failed" ]; then
  echo; echo "These packages did not install (check the name for your release):$failed"; exit 1
fi
echo "All tools installed."
