# Skill 10. Sizing, design and client communication

**Why it matters.** This is where technical knowledge meets the client. A good answer states the assumptions, gives numbers, says what happens on failure and names the open questions.

## How it works

Ask the client first. Without these numbers any design is a guess.

| Question | Why |
| --- | --- |
| Number of VMs and size of each (vCPU, RAM, disk) | CPU, RAM and storage totals |
| How busy are they (average and peak) | Overcommit ratio |
| Which workloads (databases, web, batch) | Storage type and latency need |
| Data growth per year | Capacity plan |
| Availability target (SLA), RPO and RTO | Number of nodes, backup, second site |
| Where, how many sites, power and network limits | Hardware count and design |
| Security and certification requirements | Product choice, network separation |
| Existing systems to connect or migrate | Integration, project effort |

Then size, with the calculator in this repository: [design/capacity.py](../design/capacity.py).

```bash
python3 design/capacity.py --help
python3 design/capacity.py --vms 1000 --vcpu-per-vm 8 --ram-gb-per-vm 32 --usable-tb 500 --years 3
```

**Rules used by the calculator** (all can be changed with options):

- Compute: vCPU total divided by CPU overcommit (default 4:1) gives the threads needed; RAM total at 1:1; the node count is the larger of the two, plus two spare nodes so hosts can be serviced or fail.
- Time: the load is sized for the end of the planning period (default 3 years at 25% growth a year).
- Storage: usable space times copies (default 3) gives the data to store; divide by the target fill (default 70%) to get raw capacity; round up to whole OSD nodes with a minimum of four, so Ceph can rebuild after a host loss.
- Check: after the loss of one storage node, the remaining fill must stay under the nearfull threshold (85%).

## Design review checklist

1. **Single points of failure:** power, switches, controllers, monitors, one site.
2. **Failure behaviour:** one disk, one node, one switch, one rack. What does the client see?
3. **Free space for rebuild** and for growth.
4. **Networks:** separate management, BMC, tenant, external and storage traffic; MTU written down; redundant links.
5. **Backup and restore:** where, how often, restore tested, outside the failure domain.
6. **Operations:** monitoring, updates (who, when, how without downtime), access control, documentation.
7. **Open questions** listed in the offer, not hidden.

A complete worked exercise with a *fictional* client is in [design/customer-design-1000vm.md](../design/customer-design-1000vm.md). The Ceph failure scenarios are in [design/ceph-failure-analysis.md](../design/ceph-failure-analysis.md).

## Check questions

**A client says "we need high availability". What do you ask?** What must stay available (one application or everything), for how long it may be down per month, how much data may be lost, and which failures count: a disk, a server, a rack, a whole site. High availability at one site and across two sites are very different prices.

**How do you size storage for 500 TB today, growing 25% a year for 3 years?** Apply the growth first (about 977 TB), multiply by the number of copies (3 gives about 2,930 TB), divide by the fill you plan to run at (70% gives about 4,185 TB raw), round up to whole nodes, then verify that the loss of one node still leaves the cluster below the nearfull limit. Add backup storage separately.

**The client asks for something the platform does not do.** Say so, name what it does instead, and note the question for the vendor or the product team in writing. Do not promise a roadmap feature as if it exists.
