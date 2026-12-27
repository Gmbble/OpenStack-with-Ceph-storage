#!/usr/bin/env bash
# Creates an Ubuntu 24.04 LTS lab VM with libvirt/KVM on a Fedora host.
# Run on the Fedora machine, not inside a VM:  sudo ./create-ubuntu-vm.sh
# Optional settings: VM_NAME=ubuntu-lab VCPUS=8 RAM_MB=32768 SYS_GB=200 DATA_DISKS=3 DATA_GB=100 SSH_PUB=/path/key.pub
# The VM user is "lab" with passwordless sudo. Lab VM on the default libvirt network only.
set -euo pipefail

VM_NAME="${VM_NAME:-ubuntu-lab}"
VCPUS="${VCPUS:-8}"
RAM_MB="${RAM_MB:-32768}"
SYS_GB="${SYS_GB:-200}"
DATA_DISKS="${DATA_DISKS:-3}"
DATA_GB="${DATA_GB:-100}"
IMG_DIR="${IMG_DIR:-/var/lib/libvirt/images/$VM_NAME}"
BASE_URL="https://cloud-images.ubuntu.com/noble/current"
BASE_IMG="noble-server-cloudimg-amd64.img"

die() { echo "ERROR: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "run with sudo"
[ -r /etc/os-release ] && grep -q '^ID=fedora' /etc/os-release || die "this script is for a Fedora host"
[ -e /dev/kvm ] || die "/dev/kvm is missing: enable virtualization in the BIOS"

REAL_USER="${SUDO_USER:-root}"
REAL_HOME="$(getent passwd "$REAL_USER" | cut -d: -f6)"
SSH_PUB="${SSH_PUB:-$REAL_HOME/.ssh/id_ed25519.pub}"
if [ ! -f "$SSH_PUB" ]; then
  install -d -o "$REAL_USER" -m 700 "$REAL_HOME/.ssh"
  sudo -u "$REAL_USER" ssh-keygen -q -t ed25519 -N '' -f "${SSH_PUB%.pub}"
fi

echo "== Installing host packages"
dnf install -y qemu-kvm qemu-img libvirt libvirt-daemon-config-network virt-install xorriso curl
systemctl enable --now libvirtd
virsh -c qemu:///system net-start default 2>/dev/null || true
virsh -c qemu:///system net-autostart default >/dev/null

if virsh -c qemu:///system dominfo "$VM_NAME" >/dev/null 2>&1; then
  die "a VM named $VM_NAME already exists. Remove it first: virsh destroy $VM_NAME; virsh undefine $VM_NAME --remove-all-storage"
fi

mkdir -p "$IMG_DIR"
cd "$IMG_DIR"

echo "== Downloading the Ubuntu cloud image (checked against the published SHA256)"
[ -f SHA256SUMS ] || curl -fsSL -o SHA256SUMS "$BASE_URL/SHA256SUMS"
[ -f "$BASE_IMG" ] || curl -fL -o "$BASE_IMG" "$BASE_URL/$BASE_IMG"
grep " \*\?$BASE_IMG\$" SHA256SUMS | sha256sum -c - || die "checksum mismatch: delete $BASE_IMG and run again"

echo "== Creating disks"
qemu-img create -q -f qcow2 -F qcow2 -b "$BASE_IMG" system.qcow2 "${SYS_GB}G"
disk_args=(--disk "path=$IMG_DIR/system.qcow2,format=qcow2,bus=virtio")
for i in $(seq 1 "$DATA_DISKS"); do
  qemu-img create -q -f qcow2 "data$i.qcow2" "${DATA_GB}G"
  disk_args+=(--disk "path=$IMG_DIR/data$i.qcow2,format=qcow2,bus=virtio")
done

echo "== Creating the cloud-init seed"
PUBKEY="$(cat "$SSH_PUB")"
cat > user-data <<EOF
#cloud-config
hostname: $VM_NAME
users:
  - name: lab
    groups: [sudo]
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    lock_passwd: true
    ssh_authorized_keys:
      - $PUBKEY
ssh_pwauth: false
package_update: true
EOF
cat > meta-data <<EOF
instance-id: $VM_NAME-$(date +%s)
local-hostname: $VM_NAME
EOF
xorriso -as mkisofs -quiet -output seed.iso -volid cidata -joliet -rock user-data meta-data

echo "== Starting the VM"
virt-install \
  --connect qemu:///system \
  --name "$VM_NAME" \
  --memory "$RAM_MB" --vcpus "$VCPUS" \
  --cpu host-passthrough \
  --import \
  "${disk_args[@]}" \
  --disk "path=$IMG_DIR/seed.iso,device=cdrom" \
  --network network=default,model=virtio \
  --osinfo detect=on,require=off \
  --graphics none --console pty,target_type=serial \
  --noautoconsole

echo "== Waiting for an address"
ip=""
for _ in $(seq 1 60); do
  ip="$(virsh -c qemu:///system domifaddr "$VM_NAME" 2>/dev/null | awk '/ipv4/{split($4,a,"/"); print a[1]; exit}')"
  [ -n "$ip" ] && break
  sleep 3
done

cat <<EOF

VM $VM_NAME is starting. First boot takes 2 to 5 minutes.
Connect:     ssh lab@${ip:-<address from: virsh domifaddr $VM_NAME>}
Console:     virsh -c qemu:///system console $VM_NAME   (exit with Ctrl+])
Stop:        virsh -c qemu:///system shutdown $VM_NAME
Delete all:  virsh destroy $VM_NAME; virsh undefine $VM_NAME --remove-all-storage
EOF
