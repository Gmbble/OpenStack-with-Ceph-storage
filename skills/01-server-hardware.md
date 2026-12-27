# Skill 1. Server hardware and BMC

**Why it matters.** Every node of the cloud is a physical server. Most outages start with a part that fails, and the cloud design decides whether the client notices.

## How it works

- **CPU and memory.** A server has one or more CPU sockets. Each socket has its own memory banks, so memory next to the other socket is slower (NUMA). A VM that stays on one socket is faster.
- **ECC memory.** The memory corrects one flipped bit by itself. That is a *correctable error* (CE): it is logged and the server keeps running. Two flipped bits in one word cannot be corrected: an *uncorrectable error* (UE) usually crashes the server. Rising CE counts on one module are a warning to replace it.
- **PCIe devices.** Network cards, RAID or HBA cards and NVMe disks sit on PCIe slots. A RAID controller hides the disks and presents one logical disk. An HBA passes the disks through to the system. Ceph wants an HBA or a controller in pass-through mode, because Ceph does its own copying.
- **Power.** Two power supplies on two separate feeds. One can fail, the server continues.
- **BMC.** A small separate computer on the motherboard with its own network port (iDRAC on Dell, iLO on HPE). It works when the operating system is down, as long as the server has power. It gives power control, a remote console (serial over LAN), temperature and fan sensors and the system event log (SEL). The old protocol is IPMI. The newer one is Redfish, a web API over HTTPS. Keep the BMC network isolated and change default passwords.
- **Firmware.** BIOS or UEFI, BMC, network card, HBA and disk firmware each have versions. In a cluster, keep them the same across nodes. Mixed firmware causes faults that are hard to reproduce.

| RAID level | Copies | Survives | Use |
| --- | --- | --- | --- |
| 1 | mirror | 1 disk | system disk |
| 5 | parity | 1 disk | read-heavy data, small arrays |
| 6 | double parity | 2 disks | large disk arrays |
| 10 | mirrored stripes | 1 disk per mirror pair | databases, fast writes |

## Commands and how to read the output

Script: [labs/skill-01-hardware.sh](../labs/skill-01-hardware.sh)

| Command | What it shows | What to look for |
| --- | --- | --- |
| `lscpu` | Sockets, cores, threads, NUMA nodes | `Socket(s)` and `NUMA node(s)` for placement; `Hypervisor vendor` shows you are inside a VM |
| `lsblk -d -o NAME,SIZE,ROTA,TYPE,MODEL` | Physical disks | `ROTA 1` is a spinning disk, `0` is SSD or NVMe |
| `lspci \| grep -Ei 'ethernet\|raid\|sas\|nvme'` | Network and storage controllers | Is it a RAID card or an HBA? |
| `dmidecode -t system`, `-t memory` | Model, serial number, memory slots and speed | Empty slots, mixed module sizes or speeds |
| `grep . /sys/devices/system/edac/mc/mc*/ce_count` | Memory error counters per controller | Any `ue_count` above 0; a rising `ce_count` |
| `smartctl -H -A /dev/sda` | Disk health | `Reallocated_Sector_Ct`, `Media_Wearout`, `Percentage Used` on NVMe |
| `ipmitool sel list` | BMC event log | Power supply lost, temperature, ECC events and their timestamps |
| `ipmitool sensor` | Temperatures, fans, voltages | Any sensor outside its limits |
| `ipmitool chassis status` | Power state, restore policy | `Power Restore Policy` |

## Drill: a server does not boot

Work in this order. Cheap and harmless checks come first.

1. **Power and lights.** Cables, both power supplies, indicator LEDs.
2. **BMC.** Is the BMC reachable? Read the SEL and sensors: `ipmitool -I lanplus -H BMC_IP -U USER -P PASS sel list`.
3. **Console.** Watch the boot with serial over LAN: `ipmitool ... sol activate`. Do you reach POST, the boot loader, the kernel?
4. **Boot order and disks.** Is the right device first? Is the RAID array degraded or the controller failed?
5. **Memory and CPU.** Reduce to the minimum: one module, one CPU. Add parts back one at a time.
6. **Firmware.** Was something updated just before? Roll back if possible.

BMC settings to practise on a VM with VirtualBMC:

```bash
ipmitool -I lanplus -H HOST -U USER -P PASS power status
ipmitool -I lanplus -H HOST -U USER -P PASS chassis bootdev pxe                       # next boot only
ipmitool -I lanplus -H HOST -U USER -P PASS chassis bootdev pxe options=persistent    # every boot
ipmitool -I lanplus -H HOST -U USER -P PASS chassis policy always-on                  # power restore policy
```

## Check questions

**A server does not boot. What do you check, in what order?** Power and lights, then the BMC event log and sensors, then the console, then boot order and disk or RAID state, then memory and CPU in a minimal setup, then recent firmware changes. Each step is more invasive than the last, and the first ones often name the failed part.

**Why is RAID not a backup?** RAID protects against a failed disk. A deleted file, a bad update or a ransomware attack is written to every disk at once. A backup is a separate copy that can go back in time.

**What is the difference between a correctable and an uncorrectable memory error?** A correctable error is fixed by ECC and logged. An uncorrectable error cannot be fixed and usually stops the server. Plan to replace a module whose correctable count keeps rising, before it turns into the second kind.
