# OpenStack with Ceph storage: presale study repo

**Goal.** Become a presale engineer for a private cloud built on OpenStack and Ceph (target: the KeyStack platform of ITKey). One skill is added every day. Each skill has three parts:

1. a note: how it works, in simple words (`skills/`),
2. a lab: commands run on my own lab with real output saved (`labs/`),
3. a client answer: numbers, failure behaviour, open questions (`design/`).

Only real results are stored here. If something did not work, the error text is saved and marked "not working".

## Lab

| Machine | Role | Notes |
| --- | --- | --- |
| `devstack01` | OpenStack (DevStack, stable/2025.2) | Ubuntu 24.04, 8 vCPU, 16 GB, libvirt VM |
| Ceph VM | Ceph cluster (cephadm) | Fedora Server, libvirt VM |

KeyStack is a commercial platform based on OpenStack. CNews (21 Apr 2026) reports that KeyStack 2026.1 is built on OpenStack Epoxy. This lab runs plain DevStack, so release names differ; the concepts are the same. Product details are to be checked against the vendor documentation before being stated here.

## Skills

Notes are in [skills/](skills/). Proof links are added when the lab is run.

| # | Skill | Note | Lab proof |
| --- | --- | --- | --- |
| 1 | Server hardware and BMC | [01](skills/01-server-hardware.md) | not yet |
| 2 | Linux, services, logs | [02](skills/02-linux-services-logs.md) | not yet |
| 3 | Network | [03](skills/03-network.md) | [labs/01 Neutron and floating IP](labs/01-neutron-floating-ip.md) (written, run pending) |
| 4 | Storage and backup | [04](skills/04-storage-backup.md) | [labs/05 OpenStack to Ceph](labs/05-openstack-ceph-connection.md) (written, run pending) |
| 5 | Ceph | [05](skills/05-ceph.md) | [labs/04 Ceph cluster](labs/04-ceph-cluster.md) (written, run pending) |
| 6 | OpenStack | [06](skills/06-openstack.md) | [labs/02 Horizon](labs/02-horizon-walkthrough.md), [labs/03 Kolla-Ansible](labs/03-kolla-ansible-reading.md) (written, run pending) |
| 7 | Virtualization and containers | [07](skills/07-virtualization-containers.md) | not yet |
| 8 | Automation | [08](skills/08-automation.md) | not yet |
| 9 | Monitoring and incidents | [09](skills/09-monitoring-incidents.md) | not yet |
| 10 | Sizing and client communication | [10](skills/10-sizing.md) | [design/](design/) calculator and questionnaire |

## Design

| File | What it is |
| --- | --- |
| [design/capacity.py](design/capacity.py) | Sizing calculator (compute nodes, Ceph nodes, rebuild check) |
| [design/test_capacity.py](design/test_capacity.py) | Tests for the calculator |
| [design/client-questionnaire.md](design/client-questionnaire.md) | Questions to ask a client before any number |

## Labs

| Lab | Topic |
| --- | --- |
| [01](labs/01-neutron-floating-ip.md) | Neutron networks, router, security group, floating IP, OVN view |
| [02](labs/02-horizon-walkthrough.md) | Horizon screens and the service behind each |
| [03](labs/03-kolla-ansible-reading.md) | Kolla-Ansible: read the quick start, prepare config (deploy later) |
| [04](labs/04-ceph-cluster.md) | Ceph cluster health, pools and per-service users for OpenStack |
| [05](labs/05-openstack-ceph-connection.md) | Glance, Cinder and Nova on Ceph; proof with `rbd` |

Real command output goes to `labs/results/`.

## Daily log

See [STUDY-LOG.md](STUDY-LOG.md).

## Run the calculator

```bash
python3 design/capacity.py --vms 1000 --vcpu-per-vm 8 --ram-gb-per-vm 32 --usable-tb 500 --years 3
python3 -m unittest discover -s design -p 'test_*.py' -v   # tests
```
