# Lab 02. Horizon walk-through

**Why.** Horizon is what a client sees in a demo. A presale engineer must know which service answers each screen, so he can explain what happens behind it and where to look when a screen shows an error.

**Where.** A browser, plus a terminal on `devstack01` with credentials loaded:
`cd /opt/stack/devstack && source openrc admin admin`.

**Needs** the VM `lab-vm1` from lab 01 (part 3). The floating IP does not have to work. Do this lab before the lab 01 clean-up.

**Results.** Fill `results/02-horizon-notes.md` (template is there) and save 2 screenshots. No passwords or tokens in screenshots.

## Part 1. Is Horizon running, and where

```bash
curl -sI http://localhost/dashboard | head -3     # 200 or a redirect (302) means Horizon answers
ip -br address | grep -v '^lo'                    # the address of devstack01: open http://THAT-ADDRESS/dashboard
```

Login: user `admin`, password `ADMIN_PASSWORD` from `local.conf`. Working remotely: `ssh -L 8080:localhost:80 lab@devstack01`, then open `http://localhost:8080/dashboard`.

## Part 2. Project screens against the command line

For each screen, run the command and check that both show the same data. That is the point: Horizon is only a client of the same APIs.

| Screen (Project menu) | Service | Command for the same data |
| --- | --- | --- |
| Compute, Instances | Nova | `openstack server list` |
| Network, Network Topology | Neutron | `openstack network list; openstack router list` |
| Network, Floating IPs | Neutron | `openstack floating ip list` |
| Network, Security Groups | Neutron | `openstack security group rule list lab-sg` |
| Volumes | Cinder | `openstack volume list` (empty until Ceph is connected) |

## Part 3. The service catalog

Open Project, API Access, then run:

```bash
openstack catalog list       # the same list of services and endpoints that Horizon shows
```

Write down: which service has which port? The catalog is how every client finds the services (Keystone).

## Part 4. Admin screens: where capacity and health are

Open Admin, Compute, Hypervisors, and Admin, System, System Information, then run:

```bash
openstack hypervisor list                 # the host and its state
openstack compute service list            # nova services: all should be enabled and up
openstack hypervisor show devstack01 -c vcpus -c vcpus_used -c memory_mb -c memory_mb_used
```

Note free and used vCPU and RAM. This is the first place to look for "No valid host". If the `hypervisor show` fields are named differently on your release, save the error and use the names it prints.

## Part 5. Create in Horizon, see it on the command line

In Horizon: Project, Network, Networks, Create Network, name `horizon-net`, with subnet `10.60.0.0/24`. Then:

```bash
openstack network list | grep horizon-net     # created by the GUI, visible in the CLI
openstack network delete horizon-net          # clean up (or delete it in the GUI)
```

## Part 6. Save

Screenshots: Network Topology and System Information, saved as `results/02-topology.png` and `results/02-system-info.png`. Fill in `results/02-horizon-notes.md`.

## Answer in your own words

1. A client says "the dashboard shows an error when I create a VM". Which screens and commands do you use to find the failed service?
2. Which screen shows a client where free capacity is?
3. Why can the same cloud be driven from Horizon, the CLI and Terraform?
