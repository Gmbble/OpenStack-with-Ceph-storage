# Client questionnaire (ask before any number)

Without these answers any design is a guess. Ask them first, write the answers in the
right column, then run `python3 design/capacity.py` with the numbers.

If the client does not know an answer: write your assumption, mark it **ASSUMED**, and
copy it to the "Open questions" list of the offer. Do not hide it.

| # | Question | Why we ask | Client answer | What we do with it |
| --- | --- | --- | --- | --- |
| 1 | How many VMs, and the size of each (vCPU, RAM, disk)? | CPU, RAM and storage totals | | `--vms`, `--vcpu-per-vm`, `--ram-gb-per-vm` |
| 2 | How busy are they (average and peak)? | Decides the CPU overcommit ratio | | `--cpu-overcommit` (4 is a start; less for busy or latency-sensitive loads) |
| 3 | Which workloads (databases, web, batch)? | Storage type and latency need | | Fast disks (NVMe) for databases, more capacity for batch and backup |
| 4 | Data growth per year? | Capacity plan | | `--growth`, `--years` |
| 5 | Availability target (SLA), RPO and RTO? | Number of nodes, backup, second site | | 99.9% = 43.8 min, 99.95% = 21.9 min, 99.99% = 4.4 min of downtime a month |
| 6 | Where, how many sites, power and network limits? | Hardware count and design | | Racks, power per rack, uplinks, one site or two |
| 7 | Security and certification requirements? | Product choice, network separation | | Separate networks, encryption, audit, certified components |
| 8 | Existing systems to connect or migrate? | Integration, project effort | | Migration plan, tools, downtime window |

## Follow-up when the client says "we need high availability"

- What must stay available: one application or everything?
- How long may it be down per month?
- How much data may be lost (RPO)? How long may recovery take (RTO)?
- Which failures count: a disk, a server, a rack, a whole site?

One site and two sites are very different prices. Write the answer into the offer.

## After the answers

1. Run the calculator and keep the report in the design file of this client.
2. List every ASSUMED item as an open question.
3. Go through the design review checklist in `docs/10-sizing.md`
   (single points of failure, failure behaviour, rebuild space, networks, backup,
   operations, open questions).
