#!/usr/bin/env python3
"""
capacity.py - simple sizing calculator for an OpenStack + Ceph cloud (presale use).

WHAT IT DOES
    Takes the client's numbers (VMs, size of one VM, usable storage, years) and prints
    how many compute nodes and Ceph storage nodes are needed, and what happens to the
    Ceph fill level when one storage node is lost.

WHAT IT IS NOT
    It is not a final design. It uses simple rules, and the default hardware sizes are
    ASSUMPTIONS. Change them with the options and write them down in the offer.
    Not modelled: CPU/RAM reserved for the host system, Ceph running on compute nodes,
    network, power, cooling, backup storage (size backup separately).

RULES (same as docs/10-sizing.md)
    1. Growth   : the load is sized for the END of the planning period:
                  value * (1 + growth) ** years
    2. Compute  : threads needed = total vCPU / CPU overcommit
                  RAM needed     = total RAM / RAM overcommit (default 1:1)
                  nodes          = max(nodes by CPU, nodes by RAM) + spare nodes
    3. Storage  : stored data = usable TB * copies
                  raw capacity = stored data / target fill
                  nodes        = raw / raw TB per node, rounded up, at least 4
    4. Rebuild  : after losing one storage node the remaining nodes must stay below
                  the Ceph "nearfull" level (85%). If not, add nodes until it holds.

HOW TO RUN
    python3 design/capacity.py --help
    python3 design/capacity.py --vms 1000 --vcpu-per-vm 8 --ram-gb-per-vm 32 \
                               --usable-tb 500 --years 3

    Erasure coding instead of copies: k=4, m=2 stores 1.5 times the data, so use
    --copies 1.5 and --min-storage-nodes 6 (k+m hosts are needed).

HOW TO TEST
    python3 -m unittest discover -s design -p 'test_*.py' -v
"""

import argparse
import math
import sys

# Ceph warns at 85% full. After a node loss the design must stay below this value.
NEARFULL = 0.85


def ceil_div(value, unit):
    """Round up value/unit to a whole number.

    The division is rounded to 9 decimals first, because float arithmetic can give
    2.0000000000000004 for an exact 2 and that would wrongly round up to 3.
    """
    return math.ceil(round(value / unit, 9))


def fill_after_node_loss(stored_tb, nodes, node_raw_tb):
    """Fill level (0..1) of the surviving nodes after one storage node is lost.

    stored_tb is the data including all copies. Ceph rebuilds the lost node's data
    on the others, so the same data must fit into (nodes - 1) nodes.
    """
    if nodes < 2:
        raise ValueError("need at least 2 storage nodes to survive a node loss")
    return stored_tb / ((nodes - 1) * node_raw_tb)


def _check_positive(**values):
    """Stop early with a clear message when an input is zero or negative."""
    for name, value in values.items():
        if value <= 0:
            raise ValueError(f"{name} must be greater than 0 (got {value})")


def size(vms, vcpu_per_vm, ram_gb_per_vm, usable_tb,
         years=3, growth=0.25,
         cpu_overcommit=4.0, ram_overcommit=1.0,
         copies=3.0, target_fill=0.70,
         node_threads=128, node_ram_gb=1024, node_raw_tb=192.0,
         spare_nodes=2, min_storage_nodes=4):
    """Run the sizing rules and return every step as a dictionary.

    Returning numbers (not text) keeps the logic testable; format_report() prints it.
    """
    _check_positive(vms=vms, vcpu_per_vm=vcpu_per_vm, ram_gb_per_vm=ram_gb_per_vm,
                    usable_tb=usable_tb, cpu_overcommit=cpu_overcommit,
                    ram_overcommit=ram_overcommit, copies=copies,
                    node_threads=node_threads, node_ram_gb=node_ram_gb,
                    node_raw_tb=node_raw_tb)
    if not 0 < target_fill < 1:
        raise ValueError("target_fill must be between 0 and 1 (example: 0.70)")
    if years < 0 or growth < 0 or spare_nodes < 0 or min_storage_nodes < 2:
        raise ValueError("years, growth and spare_nodes must not be negative; "
                         "min_storage_nodes must be at least 2")

    # Rule 1: growth. Everything is sized for the end of the period.
    factor = (1 + growth) ** years
    vms_end = vms * factor
    vcpu_end = vms_end * vcpu_per_vm
    ram_end_gb = vms_end * ram_gb_per_vm
    usable_end_tb = usable_tb * factor

    # Rule 2: compute. The node count is set by whichever resource runs out first.
    threads_needed = vcpu_end / cpu_overcommit
    ram_needed_gb = ram_end_gb / ram_overcommit
    nodes_by_cpu = ceil_div(threads_needed, node_threads)
    nodes_by_ram = ceil_div(ram_needed_gb, node_ram_gb)
    if nodes_by_cpu == nodes_by_ram:
        limit = "CPU and RAM"
    else:
        limit = "CPU" if nodes_by_cpu > nodes_by_ram else "RAM"
    compute_nodes = max(nodes_by_cpu, nodes_by_ram) + spare_nodes

    # Rule 3: storage. Copies multiply the data; target fill leaves free space.
    stored_tb = usable_end_tb * copies
    raw_tb = stored_tb / target_fill
    nodes_by_capacity = max(min_storage_nodes, ceil_div(raw_tb, node_raw_tb))

    # Rule 4: rebuild check. Add nodes until the surviving nodes stay below nearfull.
    storage_nodes = max(nodes_by_capacity, 2)
    while fill_after_node_loss(stored_tb, storage_nodes, node_raw_tb) >= NEARFULL:
        storage_nodes += 1

    return {
        "growth_factor": factor,
        "vms_end": vms_end, "vcpu_end": vcpu_end, "ram_end_gb": ram_end_gb,
        "usable_end_tb": usable_end_tb,
        "threads_needed": threads_needed, "ram_needed_gb": ram_needed_gb,
        "nodes_by_cpu": nodes_by_cpu, "nodes_by_ram": nodes_by_ram,
        "limit": limit, "spare_nodes": spare_nodes, "compute_nodes": compute_nodes,
        "stored_tb": stored_tb, "raw_tb": raw_tb,
        "nodes_by_capacity": nodes_by_capacity,
        "fill_normal": stored_tb / (storage_nodes * node_raw_tb),
        "fill_after_loss_at_capacity_nodes":
            fill_after_node_loss(stored_tb, nodes_by_capacity, node_raw_tb)
            if nodes_by_capacity >= 2 else None,
        "storage_nodes": storage_nodes,
        "fill_after_loss": fill_after_node_loss(stored_tb, storage_nodes, node_raw_tb),
        "inputs": {
            "vms": vms, "vcpu_per_vm": vcpu_per_vm, "ram_gb_per_vm": ram_gb_per_vm,
            "usable_tb": usable_tb, "years": years, "growth": growth,
            "cpu_overcommit": cpu_overcommit, "ram_overcommit": ram_overcommit,
            "copies": copies, "target_fill": target_fill,
            "node_threads": node_threads, "node_ram_gb": node_ram_gb,
            "node_raw_tb": node_raw_tb, "min_storage_nodes": min_storage_nodes,
        },
    }


def format_report(r):
    """Turn the result dictionary into a text report that can be pasted in an offer."""
    i = r["inputs"]
    lines = [
        f"SIZING RESULT (end of year {i['years']:g}, growth {i['growth']:.0%} a year)",
        f"  Today:           {i['vms']:g} VMs x {i['vcpu_per_vm']:g} vCPU x "
        f"{i['ram_gb_per_vm']:g} GB RAM, {i['usable_tb']:g} TB usable storage",
        f"  End of period:   {r['vms_end']:.0f} VMs, {r['vcpu_end']:.0f} vCPU, "
        f"{r['ram_end_gb']:.0f} GB RAM, {r['usable_end_tb']:.1f} TB usable",
        "",
        f"COMPUTE (one node = {i['node_threads']:g} threads, {i['node_ram_gb']:g} GB RAM)",
        f"  By CPU:  {r['threads_needed']:.0f} threads needed "
        f"(overcommit {i['cpu_overcommit']:g}:1) -> {r['nodes_by_cpu']} nodes",
        f"  By RAM:  {r['ram_needed_gb']:.0f} GB needed "
        f"(overcommit {i['ram_overcommit']:g}:1) -> {r['nodes_by_ram']} nodes",
        f"  Limited by: {r['limit']}; plus {r['spare_nodes']} spare nodes",
        f"  TOTAL compute nodes: {r['compute_nodes']}",
        "",
        f"STORAGE (one node = {i['node_raw_tb']:g} TB raw, copies = {i['copies']:g}, "
        f"target fill {i['target_fill']:.0%})",
        f"  Data stored with copies: {r['stored_tb']:.1f} TB",
        f"  Raw capacity needed:     {r['raw_tb']:.1f} TB",
        f"  Nodes by capacity (min {i['min_storage_nodes']}): {r['nodes_by_capacity']}",
    ]
    loss_at_cap = r["fill_after_loss_at_capacity_nodes"]
    if loss_at_cap is not None:
        lines.append(f"  Fill after losing 1 node with {r['nodes_by_capacity']} nodes: "
                     f"{loss_at_cap:.1%} (limit {NEARFULL:.0%})")
    lines += [
        f"  TOTAL storage nodes after rebuild check: {r['storage_nodes']}",
        f"  Fill in normal work: {r['fill_normal']:.1%}; "
        f"after losing 1 node: {r['fill_after_loss']:.1%}",
        "",
        "NOT INCLUDED: backup storage, host reserve, network, power, a second site.",
        "Hardware sizes and ratios above are assumptions: write them in the offer.",
    ]
    return "\n".join(lines)


def build_parser():
    """Command line options. Required options are the client's numbers."""
    p = argparse.ArgumentParser(
        description="Sizing calculator for an OpenStack + Ceph cloud (see file header).")
    # The client's numbers (ask them with design/client-questionnaire.md).
    p.add_argument("--vms", type=float, required=True, help="number of VMs today")
    p.add_argument("--vcpu-per-vm", type=float, required=True, help="vCPU of one VM")
    p.add_argument("--ram-gb-per-vm", type=float, required=True, help="RAM of one VM, GB")
    p.add_argument("--usable-tb", type=float, required=True,
                   help="usable storage today, TB (what the client can write)")
    p.add_argument("--years", type=float, default=3, help="planning period (default 3)")
    p.add_argument("--growth", type=float, default=0.25,
                   help="growth per year, 0.25 = 25%% (default 0.25)")
    # Design rules.
    p.add_argument("--cpu-overcommit", type=float, default=4.0,
                   help="vCPU per physical thread (default 4)")
    p.add_argument("--ram-overcommit", type=float, default=1.0,
                   help="RAM overcommit (default 1, keep near 1)")
    p.add_argument("--copies", type=float, default=3.0,
                   help="copies of data; 1.5 for erasure coding k=4 m=2 (default 3)")
    p.add_argument("--target-fill", type=float, default=0.70,
                   help="planned fill of raw capacity (default 0.70)")
    p.add_argument("--spare-nodes", type=int, default=2,
                   help="extra compute nodes for failure and service (default 2)")
    p.add_argument("--min-storage-nodes", type=int, default=4,
                   help="minimum storage nodes (default 4; 6 for EC k=4 m=2)")
    # Hardware assumptions. Replace with the real server model.
    p.add_argument("--node-threads", type=int, default=128,
                   help="threads per compute node (default 128 = 2 x 32 cores x 2)")
    p.add_argument("--node-ram-gb", type=float, default=1024,
                   help="RAM per compute node, GB (default 1024)")
    p.add_argument("--node-raw-tb", type=float, default=192.0,
                   help="raw disk per storage node, TB (default 192 = 12 x 16 TB)")
    return p


def main(argv=None):
    """Parse options, run the sizing, print the report. Returns the exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = size(
            vms=args.vms, vcpu_per_vm=args.vcpu_per_vm,
            ram_gb_per_vm=args.ram_gb_per_vm, usable_tb=args.usable_tb,
            years=args.years, growth=args.growth,
            cpu_overcommit=args.cpu_overcommit, ram_overcommit=args.ram_overcommit,
            copies=args.copies, target_fill=args.target_fill,
            node_threads=args.node_threads, node_ram_gb=args.node_ram_gb,
            node_raw_tb=args.node_raw_tb, spare_nodes=args.spare_nodes,
            min_storage_nodes=args.min_storage_nodes)
    except ValueError as err:
        parser.error(str(err))  # prints the message and exits with code 2
    print(format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
