# Lab 03. Kolla-Ansible: read the quick start in detail

**Why.** Kolla-Ansible deploys OpenStack services from container images with Ansible. It is closer to how a production cloud is installed and upgraded than DevStack, which installs from git for testing. A presale engineer must explain that difference.

**Source.** The official Kolla-Ansible "Quick Start for deployment/evaluation", read on 2027-01-01 from the "latest" (development) docs. When you deploy, read the page of the stable release you use: <https://docs.openstack.org/kolla-ansible/latest/user/quickstart.html> has a version selector.

**No deployment today.** It needs a fresh VM with 2 network interfaces, 8 GB RAM and 40 GB disk. Deploy it later, after the DevStack and Ceph part is in the repo.

## What the quick start says, in order

| Step | Commands or settings | Why |
| --- | --- | --- |
| Host | 2 network interfaces, 8 GB RAM, 40 GB disk | One interface for management, one for external traffic |
| Dependencies | Ubuntu: `sudo apt install git python3-dev libffi-dev gcc libssl-dev libdbus-glib-1-dev python3-venv` | Build tools for the Python packages |
| Virtual environment | `python3 -m venv /path/to/venv`, `source /path/to/venv/bin/activate`, `pip install -U pip` | Keeps Kolla's packages away from the system Python |
| Install | `pip install git+https://opendev.org/openstack/kolla-ansible@<branch>` | Use the branch of the release you want |
| Config files | `sudo mkdir -p /etc/kolla`, `sudo chown $USER:$USER /etc/kolla`, copy `etc_examples/kolla/*` from the venv to `/etc/kolla`, copy the `all-in-one` inventory | `globals.yml` (settings), `passwords.yml`, inventory (which hosts) |
| Galaxy deps | `kolla-ansible install-deps` | Ansible roles and collections Kolla needs |
| Passwords | `kolla-genpwd` | Fills the blank values in `/etc/kolla/passwords.yml` |
| Settings | see below | |
| Deploy | `kolla-ansible bootstrap-servers -i ./all-in-one`, then `prechecks`, then `deploy` | Install Docker and host setup; check; install the services |
| After | `kolla-ansible post-deploy` writes `/etc/kolla/clouds.yaml`; install `python-openstackclient` | Credentials for the `openstack` command |

## The four settings in `/etc/kolla/globals.yml` to understand

| Setting | Meaning |
| --- | --- |
| `kolla_base_distro` | Linux inside the containers: debian, rocky or ubuntu (the guide recommends Rocky Linux 10 or Ubuntu 24.04) |
| `network_interface` | Management network interface |
| `neutron_external_interface` | External interface for floating IPs; it must have **no IP address**, because Neutron uses it directly |
| `kolla_internal_vip_address` | An unused address on the management network; the control plane answers on it |

Services are switched on with `enable_*: "yes"` style options in the same file (see the guide for the exact form of your release).

## Not said on that page (check before deploying)

- It gives no Ansible version; it comes with the package.
- It says nothing about nested virtualization. In a VM, check `ls /dev/kvm`; without it, the compute service must use plain QEMU (slow).
- It does not cover a host with one network interface.
- Connecting Kolla to an existing Ceph cluster has its own guide in the same documentation ("External Ceph"). Read it next; it was not read for this note.

## Answer in your own words

1. What is the difference between DevStack and Kolla-Ansible, and which would you show a client as "how production looks"?
2. Why must `neutron_external_interface` have no IP address?
3. What does each of `bootstrap-servers`, `prechecks` and `deploy` do, and why are they separate?
4. What is the VIP for, and why does a one-node cloud still need one in the settings?
