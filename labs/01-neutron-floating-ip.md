# Lab 01. Neutron: network, router, security group, floating IP

**Why.** A client asks "how does my VM reach the internet, and how do they reach it?". The answer is this path: VM port, security group, virtual switch, tunnel, virtual router, NAT (floating IP), external bridge. Here you build each piece by hand and see it.

**Where.** On `devstack01`, as the user that installed DevStack. Paths below are the DevStack defaults; adjust if yours differ.

## Step 0. Record the session and load credentials

```bash
mkdir -p ~/results
script -a ~/results/01-neutron.txt      # records everything until you type: exit
cd /opt/stack/devstack && source openrc admin admin   # admin credentials for the openstack client
```

Do not run `env` or print `openrc` while recording: they contain the password.

## Step 1. Look at what DevStack created

```bash
openstack network list
openstack subnet list
openstack router list
openstack router show router1 -c external_gateway_info   # the router's link to the external network
openstack network agent list                              # OVN agents should be alive
```

Look for: a `private` network, a `public` (external) network, and a router between them.

## Step 2. Build your own network and router

```bash
openstack network create lab-net
openstack subnet create --network lab-net --subnet-range 10.50.0.0/24 lab-subnet
openstack router create lab-router
openstack router add subnet lab-router lab-subnet          # inside leg of the router
openstack router set --external-gateway public lab-router  # outside leg: this gives SNAT
openstack router show lab-router -c external_gateway_info
```

## Step 3. Security group: closed by default, open what you need

```bash
openstack security group create lab-sg
openstack security group rule create --protocol icmp lab-sg
openstack security group rule create --protocol tcp --dst-port 22 lab-sg
openstack security group rule list lab-sg
```

## Step 4. Start a VM

```bash
openstack image list       # pick a small image (DevStack usually has a cirros image)
openstack flavor list      # pick the smallest flavour
openstack server create --image <IMAGE> --flavor <FLAVOR> \
  --network lab-net --security-group lab-sg --wait lab-vm1
openstack server show lab-vm1 -c status -c addresses -c fault
```

Expected: `status ACTIVE`, an address in `10.50.0.0/24`. If `ERROR`, read `fault` and save it: that is a lab result too.

## Step 5. Floating IP

```bash
openstack floating ip create public                  # note the address it prints
openstack server add floating ip lab-vm1 <FLOATING_IP>
openstack floating ip list
ping -c3 <FLOATING_IP>                               # from devstack01 itself
```

Expected: replies. Other machines reach the address only if they have a route to the external network.

## Step 6. Look at the same thing in OVN

```bash
ROUTER=neutron-$(openstack router show lab-router -c id -f value)   # Neutron names OVN routers this way
sudo ovn-nbctl show | head -40                    # logical switches and routers
sudo ovn-nbctl lr-nat-list "$ROUTER"              # the floating IP is a NAT rule here
sudo ovs-vsctl show | head -40                    # physical bridges: br-int, br-ex
```

If the `ovn-nbctl` command is missing or fails, save the error and note which network backend `openstack network agent list` shows.

## Step 7. Break it and fix it (fault finding)

```bash
openstack security group rule list lab-sg --protocol icmp -c ID   # find the ICMP rule id
openstack security group rule delete <RULE_ID>
ping -c3 <FLOATING_IP>                               # now fails: the packet is dropped by the security group
openstack security group rule create --protocol icmp lab-sg
ping -c3 <FLOATING_IP>                               # works again
```

Lesson: a VM that is up, with a correct floating IP, still does not answer when the security group blocks the protocol. Check it first.

## Step 8. Clean up (order matters: the router needs its ports removed first)

```bash
openstack server delete lab-vm1 --wait
openstack floating ip delete <FLOATING_IP>
openstack router unset --external-gateway lab-router
openstack router remove subnet lab-router lab-subnet
openstack router delete lab-router
openstack subnet delete lab-subnet
openstack network delete lab-net
openstack security group delete lab-sg
exit                                                 # stops recording
```

## Save

```bash
grep -inE 'password|secret|token' ~/results/01-neutron.txt   # must print nothing
```

Copy `~/results/01-neutron.txt` to `labs/results/` in the repo.

## Answer in your own words (client language)

1. How does a VM on a private network reach the internet? Name each hop.
2. What is the difference between SNAT and a floating IP?
3. A VM runs but does not answer ping on its floating IP. What do you check, in order?
