# Lab 02. Horizon walk-through

**Why.** Horizon is what a client sees in a demo. In a presale demo you must know which service answers each screen, so you can explain what happens behind it and where to look when a screen shows an error.

**Open it.** `http://<devstack01 address>/dashboard`. The admin password is `ADMIN_PASSWORD` in your `local.conf`. Never put it in the repo or in a screenshot.

```bash
curl -sI http://localhost/dashboard | head -3    # on devstack01: a redirect or 200 means Horizon is running
```

Working remotely? `ssh -L 8080:localhost:80 <user>@devstack01`, then open `http://localhost:8080/dashboard`.

## Screens to visit and what is behind them

Fill the last column by looking at the screen while your lab VM from lab 01 exists (run lab 01 up to step 5 first, and do this lab before its clean-up).

| Screen | Service behind it | What to notice |
| --- | --- | --- |
| Project, Compute, Instances | Nova | Status, flavour, host, addresses of `lab-vm1` |
| Project, Network, Network Topology | Neutron (and Nova) | The picture of your network, router and VM |
| Project, Network, Floating IPs | Neutron | The address from lab 01 and what it is attached to |
| Project, Network, Security Groups | Neutron | The rules of `lab-sg` |
| Project, Volumes | Cinder | Volumes; empty until Ceph is connected |
| Project, API Access | Keystone (service catalog) | The list of service endpoints |
| Admin, Compute, Hypervisors | Nova and Placement | Free and used vCPU and RAM: where you look first for "No valid host" |
| Admin, System, System Information | all services | Which services are up |

## Save

Take one screenshot of Network Topology and one of System Information. Check that no password or token is visible. Save them in `labs/results/` as `02-topology.png` and `02-system-info.png`.

## Answer in your own words

1. A client says "the dashboard shows an error when I create a VM". Which screens and commands do you use to find the failed service?
2. Which Horizon screen would you use to show a client where free capacity is?
