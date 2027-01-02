# Lab 03. Kolla-Ansible: read, prepare, (later) deploy

**Why.** Kolla-Ansible deploys OpenStack services from container images with Ansible. It is closer to how a production cloud is installed and upgraded than DevStack, which installs from git for testing. A presale engineer must explain that difference.

**Source.** The official "Quick Start for deployment/evaluation": <https://docs.openstack.org/kolla-ansible/latest/user/quickstart.html> ("latest" is the development version; use the page of the stable release you deploy, there is a version selector).

**Results.** Fill `results/03-kolla-notes.md`. Never commit `/etc/kolla/passwords.yml`.

## Part 1. Read and answer (no commands)

What the quick start says, in order:

| Step | What | Why |
| --- | --- | --- |
| Host | 2 network interfaces, 8 GB RAM, 40 GB disk | One interface for management, one for external traffic |
| Virtual environment | `python3 -m venv`, then `pip install` kolla-ansible of your release | Keeps Kolla's packages away from the system Python |
| Config | copy `globals.yml`, `passwords.yml` to `/etc/kolla`, copy the `all-in-one` inventory | Settings, secrets, and which hosts |
| Passwords | `kolla-genpwd` | Fills the blank values in `passwords.yml` |
| Deploy | `bootstrap-servers`, then `prechecks`, then `deploy` | Host setup (Docker); safety checks; install the services |
| After | `kolla-ansible post-deploy` writes `clouds.yaml` | Credentials for the `openstack` command |

Four settings to understand:

| Setting | Meaning |
| --- | --- |
| `kolla_base_distro` | Linux inside the containers: debian, rocky or ubuntu (the guide recommends Rocky Linux 10 or Ubuntu 24.04) |
| `network_interface` | Management network interface |
| `neutron_external_interface` | External interface for floating IPs; must have **no IP address**, Neutron uses it directly |
| `kolla_internal_vip_address` | An unused address on the management network; the API answers on it |

Not said on that page, check before deploying: no Ansible version is pinned; nothing about nested virtualization (in a VM check `ls /dev/kvm`, without it the compute service must use plain QEMU); no single-interface host; connecting to an existing Ceph has its own guide ("External Ceph"), read it after Part 3.

Answer the four questions at the end of this file in `results/03-kolla-notes.md`.

## Part 2. Prepare a workspace (nothing is deployed)

Use a **fresh Ubuntu 24.04 VM** or any clean Linux machine. Not `devstack01`: it would mix two installs.

```bash
sudo apt update
sudo apt install -y git python3-dev libffi-dev gcc libssl-dev libdbus-glib-1-dev python3-venv   # from the quick start
python3 -m venv ~/kolla-venv && source ~/kolla-venv/bin/activate    # isolated Python
pip install -U pip
git ls-remote --heads https://opendev.org/openstack/kolla-ansible | grep -oE 'stable/20[0-9]{2}\.[12]'   # which release branches exist
```

Choose a branch from that list and put it in a variable (no angle brackets, no guessing):

```bash
KOLLA_BRANCH=stable/2025.2        # EDIT: a branch printed above
pip install "git+https://opendev.org/openstack/kolla-ansible@$KOLLA_BRANCH"
kolla-ansible --version 2>/dev/null || pip show kolla-ansible | head -3   # proves the install
```

## Part 3. Configuration files (still nothing deployed)

```bash
sudo mkdir -p /etc/kolla && sudo chown $USER:$USER /etc/kolla   # the config home
cp -r ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/* /etc/kolla   # globals.yml, passwords.yml
cp ~/kolla-venv/share/kolla-ansible/ansible/inventory/all-in-one ~/      # one-host inventory
kolla-ansible install-deps                                              # Ansible roles and collections Kolla needs
kolla-genpwd                                                            # fills passwords.yml; do NOT print or commit it
ls -l /etc/kolla ~/all-in-one
ip -br address                                                          # find your interface names for the next command
```

Put the four settings in a separate file, so `globals.yml` stays untouched (the docs allow extra files in `/etc/kolla/globals.d/`). Edit the three values to match your VM:

```bash
NET_IF=ens3; EXT_IF=ens4; VIP=192.168.122.250     # EDIT: management interface, external interface (no IP!), a FREE address
sudo mkdir -p /etc/kolla/globals.d
sudo tee /etc/kolla/globals.d/10-lab.yml <<EOF
# Lab settings for a one-node Kolla-Ansible test. No secrets in this file.
kolla_base_distro: "ubuntu"
network_interface: "$NET_IF"
neutron_external_interface: "$EXT_IF"
kolla_internal_vip_address: "$VIP"
EOF
cat /etc/kolla/globals.d/10-lab.yml
ansible -i ~/all-in-one all -m ping     # the inventory works: expect "pong"
```

A copy without real values is in [kolla/10-lab.yml.example](kolla/10-lab.yml.example). This file has no secrets and may be committed.

## Part 4. Deploy (only after we agree; needs the 8 GB, 2 NIC, 40 GB VM)

```bash
kolla-ansible bootstrap-servers -i ~/all-in-one   # installs Docker and host setup
kolla-ansible prechecks -i ~/all-in-one           # stops here if something is wrong: read it before going on
kolla-ansible deploy -i ~/all-in-one              # installs the services as containers
kolla-ansible post-deploy                         # writes /etc/kolla/clouds.yaml
```

## Answer in your own words

1. What is the difference between DevStack and Kolla-Ansible, and which would you show a client as "how production looks"?
2. Why must `neutron_external_interface` have no IP address?
3. What do `bootstrap-servers`, `prechecks` and `deploy` do, and why are they separate?
4. What is the VIP for, and why does a one-node cloud still set one?
