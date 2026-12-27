# Cloud and Ceph infrastructure notes

How a private cloud works from the hardware up: what each part does, how to check it, how it fails and how to explain it to a client. The reference stack is OpenStack with Ceph storage.

## Background

- Customer account manager in IT and network equipment supply projects, with a degree in applied informatics (2026).
- Hands-on practice: Linux diagnostics, RAID and LVM, TCP/IP and VLAN, Grafana and Prometheus, Docker, BMC tools (iDRAC, iLO), virtual machines, Ansible basic, Kubernetes.
- Direction: technical presale and project roles on cloud and server infrastructure.

## Skills

| # | Topic |
| --- | --- |
| 1 | [Server hardware and BMC](skills/01-server-hardware.md) |
| 2 | [Linux, services and logs](skills/02-linux-services-logs.md) |
| 3 | [Network](skills/03-network.md) |
| 4 | [Storage and backup](skills/04-storage-backup.md) |
| 5 | [Ceph](skills/05-ceph.md) |
| 6 | [OpenStack](skills/06-openstack.md) |
| 7 | [Virtualization and containers](skills/07-virtualization-containers.md) |
| 8 | [Automation](skills/08-automation.md) |
| 9 | [Monitoring and incidents](skills/09-monitoring-incidents.md) |
| 10 | [Sizing and client communication](skills/10-presale.md) |

## Design work

- [Private cloud for 1000 VMs](design/customer-design-1000vm.md) (fictional client)
- [Ceph failure analysis](design/ceph-failure-analysis.md)
- [Capacity calculator](design/capacity.py)

## Labs

[Scripts that install the tools, build lab clusters and collect reports](labs/README.md). Reports from lab machines go to `labs/results/`.

## Notes

- Commands are meant for lab machines.
- Facts about ITKey and KeyStack come from [itkey.tech](https://itkey.tech/) and [docs.keystack.ru](https://docs.keystack.ru/).
