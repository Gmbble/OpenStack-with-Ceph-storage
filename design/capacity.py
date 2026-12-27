#!/usr/bin/env python3
"""Rough sizing for an OpenStack + Ceph cloud.

Every input is an assumption. Change the options to match the real client,
then confirm the result with an engineer and the hardware vendor.

Example:
    python3 capacity.py --vms 1000 --vcpu-per-vm 8 --ram-gb-per-vm 32 --usable-tb 500 --years 3
"""
import argparse
import math


def parse():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vms", type=int, default=1000, help="number of VMs")
    p.add_argument("--vcpu-per-vm", type=float, default=8)
    p.add_argument("--ram-gb-per-vm", type=float, default=32)
    p.add_argument("--usable-tb", type=float, default=500, help="usable Ceph capacity the client needs")
    p.add_argument("--cpu-overcommit", type=float, default=4.0, help="vCPU per hardware thread")
    p.add_argument("--ram-overcommit", type=float, default=1.0, help="1.0 means no memory overcommit")
    p.add_argument("--threads-per-node", type=int, default=192, help="hardware threads per compute node")
    p.add_argument("--reserved-threads", type=int, default=16, help="threads kept for the host")
    p.add_argument("--ram-gb-per-node", type=float, default=1536)
    p.add_argument("--reserved-ram-gb", type=float, default=64)
    p.add_argument("--spare-compute", type=int, default=2, help="extra compute nodes to survive one failure")
    p.add_argument("--replicas", type=int, default=3, help="Ceph pool size")
    p.add_argument("--target-fill", type=float, default=0.70, help="planned maximum fill of raw space")
    p.add_argument("--osd-tb", type=float, default=15.36, help="capacity of one OSD disk, TB")
    p.add_argument("--osds-per-node", type=int, default=12)
    p.add_argument("--min-storage-nodes", type=int, default=4,
                   help="replicas + 1, so Ceph can rebuild after losing one host")
    p.add_argument("--growth", type=float, default=0.25, help="yearly growth of VMs and data (0.25 = 25%%)")
    p.add_argument("--years", type=int, default=3, help="size for the load at the end of this period")
    p.add_argument("--backup-factor", type=float, default=2.0, help="backup space per TB of client data")
    p.add_argument("--recovery-gbs", type=float, default=5.0, help="assumed Ceph recovery speed, GB per second")
    return p.parse_args()


def main():
    a = parse()

    factor = (1 + a.growth) ** a.years
    data_tb = a.usable_tb * factor

    # Compute
    vcpu_total = a.vms * factor * a.vcpu_per_vm
    ram_total = a.vms * factor * a.ram_gb_per_vm
    usable_threads = a.threads_per_node - a.reserved_threads
    usable_ram = a.ram_gb_per_node - a.reserved_ram_gb
    nodes_by_cpu = math.ceil(vcpu_total / a.cpu_overcommit / usable_threads)
    nodes_by_ram = math.ceil(ram_total / a.ram_overcommit / usable_ram)
    compute_nodes = max(nodes_by_cpu, nodes_by_ram) + a.spare_compute
    limit = "RAM" if nodes_by_ram >= nodes_by_cpu else "CPU"

    # Storage
    data_raw = data_tb * a.replicas
    raw_needed = data_raw / a.target_fill
    osds_needed = math.ceil(raw_needed / a.osd_tb)
    storage_nodes = max(a.min_storage_nodes, math.ceil(osds_needed / a.osds_per_node))
    osds = storage_nodes * a.osds_per_node
    raw_installed = osds * a.osd_tb
    usable_at_target = raw_installed * a.target_fill / a.replicas
    raw_after_loss = (storage_nodes - 1) * a.osds_per_node * a.osd_tb
    fill_after_loss = data_raw / raw_after_loss

    print("INPUT (assumptions)")
    print(f"  VMs: {a.vms}, {a.vcpu_per_vm:g} vCPU and {a.ram_gb_per_vm:g} GB each")
    print(f"  Client data today: {a.usable_tb:g} TB, growth {a.growth:.0%} a year, sized for year {a.years}")
    print(f"  Overcommit: CPU {a.cpu_overcommit:g}:1, RAM {a.ram_overcommit:g}:1")
    print(f"  Ceph: {a.replicas} copies, plan to fill at most {a.target_fill:.0%} of raw space\n")

    print("COMPUTE")
    print(f"  vCPU needed: {vcpu_total:,.0f}, RAM needed: {ram_total:,.0f} GB")
    print(f"  Nodes needed by CPU: {nodes_by_cpu}, by RAM: {nodes_by_ram} (limit: {limit})")
    print(f"  Compute nodes with {a.spare_compute} spare: {compute_nodes}\n")

    print("STORAGE (Ceph)")
    print(f"  Data copies on disk: {data_raw:,.0f} TB")
    print(f"  Raw space needed at {a.target_fill:.0%} fill: {raw_needed:.1f} TB")
    print(f"  Storage nodes: {storage_nodes} with {a.osds_per_node} OSDs of {a.osd_tb:g} TB each ({osds} OSDs)")
    print(f"  Raw installed: {raw_installed:.1f} TB, usable at planned fill: {usable_at_target:.1f} TB")
    status = "OK" if fill_after_loss < 0.85 else ("TIGHT: above the 85% nearfull warning" if fill_after_loss < 0.90 else "NOT OK: above the 90% backfillfull limit")
    print(f"  After losing one storage node, fill would be {fill_after_loss:.0%} ({status})\n")

    rebuild_tb = fill_after_loss * a.osds_per_node * a.osd_tb
    print("BACKUP AND TIME")
    print(f"  Backup target (separate storage): {data_tb * a.backup_factor:,.0f} TB")
    print(f"  Rebuild after losing a storage node: about {rebuild_tb:.0f} TB, "
          f"{rebuild_tb * 1000 / a.recovery_gbs / 3600:.1f} h at {a.recovery_gbs:g} GB/s")
    print(f"  Full restore of all data: {data_tb * 1000 / a.recovery_gbs / 3600:.0f} h at {a.recovery_gbs:g} GB/s\n")

    print("OTHER NODES")
    print("  Controllers: 3 (database and message queue need a majority)")
    print("  Plus: switches, BMC network, backup target, monitoring node. Not sized here.")


if __name__ == "__main__":
    main()
