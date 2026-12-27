# Design exercise: private cloud for 1000 VMs

The client in this exercise is **fictional**. All numbers are assumptions to show the method. A real offer needs the client's data and confirmation from engineers and vendors.

## Request and assumptions

| Item | Assumption |
| --- | --- |
| VMs today | 1000, each 8 vCPU and 32 GB RAM on average |
| Data today | 500 TB usable |
| Growth and period | 25% a year, 3 years |
| Overcommit | CPU 4:1, RAM 1:1 |
| Compute node | 2 CPUs with 48 cores each (192 threads), 1536 GB RAM |
| Storage node | 12 NVMe OSDs of 15.36 TB |
| System disks | 2 x 960 GB mirrored in every server |
| Protection | 3 copies, planned fill at most 70% |

## Sizing result

`python3 design/capacity.py` with its default values:

```text
INPUT (assumptions)
  VMs: 1000, 8 vCPU and 32 GB each
  Client data today: 500 TB, growth 25% a year, sized for year 3
  Overcommit: CPU 4:1, RAM 1:1
  Ceph: 3 copies, plan to fill at most 70% of raw space

COMPUTE
  vCPU needed: 15,625, RAM needed: 62,500 GB
  Nodes needed by CPU: 23, by RAM: 43 (limit: RAM)
  Compute nodes with 2 spare: 45

STORAGE (Ceph)
  Data copies on disk: 2,930 TB
  Raw space needed at 70% fill: 4185.3 TB
  Storage nodes: 23 with 12 OSDs of 15.36 TB each (276 OSDs)
  Raw installed: 4239.4 TB, usable at planned fill: 989.2 TB
  After losing one storage node, fill would be 72% (OK)

BACKUP AND TIME
  Backup target (separate storage): 1,953 TB
  Rebuild after losing a storage node: about 133 TB, 7.4 h at 5 GB/s
  Full restore of all data: 54 h at 5 GB/s

OTHER NODES
  Controllers: 3 (database and message queue need a majority)
  Plus: switches, BMC network, backup target, monitoring node. Not sized here.
```

| Role | Servers |
| --- | --- |
| Compute | 45 (43 by RAM, plus 2 spare) |
| Ceph storage | 23 |
| Controllers | 3 |
| Monitoring and deployment | 2 |

RAM, not CPU, sets the compute count. If real VMs use less memory than assigned, measure it before buying.

## Networks

| Network | Links per server | MTU | Purpose |
| --- | --- | --- | --- |
| BMC | 1 x 1 GbE | 1500 | Power, console, hardware log |
| Management and API | 2 x 25 GbE bond | 1500 | Services and administration |
| Tenant (overlay) and external | 2 x 25 GbE bond | 9000 physical | VM traffic in tunnels |
| Ceph public | 2 x 100 GbE bond | 9000 | VMs to storage |
| Ceph cluster | 2 x 100 GbE bond | 9000 | Copies and rebuild |

```mermaid
flowchart LR
  U[Users] --> LB[Load balancer]
  LB --> C[3 controllers]
  C --> N[45 compute nodes]
  N --> S[23 Ceph storage nodes]
  S --> B[Backup storage, separate]
  M[Monitoring] -.-> C
  M -.-> N
  M -.-> S
```

## Failure cases

| Failure | What the client sees | Action |
| --- | --- | --- |
| One disk | Nothing; Ceph copies the data again | Replace the disk |
| One storage node | Slower I/O during rebuild (about 7 h at the assumed speed); fill rises to 72% | Repair the node |
| One compute node | Its VMs stop and are started on other nodes | Evacuate, repair |
| One controller | Nothing | Repair before a second one fails |
| One rack | Depends on the placement rule. Use at least 4 racks and rack as the Ceph failure domain | Confirm power and switch layout |
| Whole site | Service down | Needs a second site; not in this design |

## Backup and recovery time

- Separate backup storage of about 1,950 TB (two times the data at year 3).
- A full restore of 977 TB takes about 54 hours even at 5 GB/s. If the client needs a shorter RTO, plan replication to a second system and restore critical VMs first.

## Risks and open questions

1. Real average and peak load of the VMs.
2. Which workloads are databases and need low latency.
3. Required RPO, RTO and SLA.
4. Number of racks, power per rack and switch ports.
5. Certification and software registry requirements.
6. Recovery speed of 5 GB/s is an assumption; measure it in a proof of concept.
