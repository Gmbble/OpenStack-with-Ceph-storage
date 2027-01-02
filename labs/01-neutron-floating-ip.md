# Lab 01. Neutron: network, router, security group, floating IP

**Why.** A client asks "how does my VM reach the internet, and how do they reach it?". The answer is this path: VM port, security group, virtual switch, tunnel, virtual router, NAT (floating IP), external bridge. Here you build each piece by hand and see it.

**Where.** On `devstack01`. Paths are DevStack defaults; adjust if yours differ.
**Results.** Paste each part's output into `results/01-neutron.txt` (one `### Part N` header per part, real output only). Do not use a raw `script` log: it contains control characters.

Every command block below uses real names or shell variables. Never type `<` `>` around a value.

## Part 1. Look at what DevStack created

```bash
cd /opt/stack/devstack && source openrc admin admin    # admin credentials; repeat in every new terminal
openstack network list                                  # expect: public, private
openstack subnet list
openstack router list                                   # expect: router1
openstack router show router1 -c external_gateway_info  # the router's link to "public"; enable_snat true
openstack network agent list                            # OVN agents alive (:-)
```

## Part 2. Your own network, router and security group

```bash
openstack network create lab-net
openstack subnet create --network lab-net --subnet-range 10.50.0.0/24 lab-subnet
openstack router create lab-router
openstack router add subnet lab-router lab-subnet            # inside leg
openstack router set --external-gateway public lab-router    # outside leg (gives SNAT)
openstack router show lab-router -c external_gateway_info -c interfaces_info
openstack security group create lab-sg                       # closed by default
openstack security group rule create --protocol icmp lab-sg
openstack security group rule create --protocol tcp --dst-port 22 lab-sg
openstack security group rule list lab-sg -c "IP Protocol" -c "Port Range" -c Direction
```

Neutron allows two networks with the same name. If a command was interrupted, check with `openstack network list | grep lab-net` before repeating it.

## Part 3. Start a VM

```bash
openstack image list -c Name -c Status
openstack flavor list -c Name -c VCPUs -c RAM -c Disk
openstack server create --image cirros-0.6.3-x86_64-disk --flavor cirros256 \
  --network lab-net --security-group lab-sg --wait lab-vm1     # use names from the two lists above
openstack server show lab-vm1 -c status -c addresses -c fault  # ACTIVE, lab-net=10.50.0.x
```

## Part 4. Floating IP

```bash
openstack server show lab-vm1 -c status -c addresses
FIP=$(openstack floating ip create public -c floating_ip_address -f value); echo $FIP   # from 172.24.4.0/24
openstack server add floating ip lab-vm1 $FIP
openstack floating ip list -c "Floating IP Address" -c "Fixed IP Address" -c Status
ping -c3 $FIP                                           # from devstack01 itself
```

`$FIP` exists only in this terminal. In a new one: `FIP=` followed by the address from the list.

## Part 5. If the ping fails: find where the packets stop

Keep the failed ping in the results as "before the fix".

```bash
ip -br address show br-ex          # host leg of the external bridge: expect 172.24.4.1/24 and UP
ping -c2 172.24.4.92               # EDIT: the outside address of lab-router (Part 2 output): a reply means host-to-router works
ip neigh show $FIP                 # right after a failed ping: FAILED or INCOMPLETE = nobody answers ARP
sudo ovn-nbctl lr-nat-list neutron-$(openstack router show lab-router -c id -f value)   # expect dnat_and_snat FIP -> 10.50.0.x
openstack console log show lab-vm1 | tail -15           # did the VM boot and get its address?
```

| Finding | Meaning and fix |
| --- | --- |
| `br-ex` has no `172.24.4.1/24` or is DOWN | DevStack sets it at runtime; it is lost after a reboot. `sudo ip addr add 172.24.4.1/24 dev br-ex; sudo ip link set br-ex up` |
| Router address replies, floating IP does not, ARP FAILED | NAT rule missing or ARP unanswered: check `lr-nat-list` |
| Console log shows no DHCP lease | The VM never got its address: the problem is inside the VM |

Write in the results what you found and what fixed it.

## Part 6. Break it and fix it (security group)

```bash
RULE=$(openstack security group rule list lab-sg --protocol icmp --ingress -c ID -f value)   # the ICMP rule id
openstack security group rule delete $RULE
ping -c3 $FIP                                           # fails: the security group drops the packet
openstack security group rule create --protocol icmp lab-sg
ping -c3 $FIP                                           # works again
```

Lesson: a running VM with a correct floating IP still does not answer when the security group blocks the protocol. Check it first.

## Part 7. The same thing in OVN

```bash
ROUTER=neutron-$(openstack router show lab-router -c id -f value)   # Neutron names OVN routers like this
sudo ovn-nbctl show | head -40                    # logical switches and routers
sudo ovn-nbctl lr-nat-list $ROUTER                # the floating IP is a NAT rule
sudo ovs-vsctl show | head -40                    # physical bridges: br-int, br-ex
```

## Part 8. Clean up (order matters)

Do this only after lab 02 is done (it uses `lab-vm1`).

```bash
openstack server delete lab-vm1 --wait
openstack floating ip delete $FIP
openstack router unset --external-gateway lab-router
openstack router remove subnet lab-router lab-subnet
openstack router delete lab-router
openstack subnet delete lab-subnet
openstack network delete lab-net
openstack security group delete lab-sg
```

Check the results file for secrets: `grep -inE 'password|secret|token' results/01-neutron.txt` must print nothing.

## Answer in your own words (client language)

1. How does a VM on a private network reach the internet? Name each hop.
2. What is the difference between SNAT and a floating IP?
3. A VM runs but does not answer ping on its floating IP. What do you check, in order?
