# Skill 3. Network

**Why it matters.** Ceph and OpenStack use the network heavily. A healthy server on a bad network makes the whole cloud slow or split. Many "the cloud is broken" tickets are network tickets.

## How it works

- **Layers.** Ethernet moves frames inside one network. IP routes packets between networks. TCP and UDP add ports. DNS turns names into addresses.
- **VLAN.** A tag on the Ethernet frame (802.1Q) separates several networks on one cable. A switch port is either *access* (one VLAN) or *trunk* (many tagged VLANs). A VLAN missing on one trunk port is a classic fault.
- **Bonding.** Two network cards act as one. `active-backup` needs no switch setup. `802.3ad` (LACP) needs matching switch configuration and uses both links.
- **MTU.** The largest packet a link carries. The usual value is 1500. Storage networks often use 9000 (jumbo frames). Every device on the path must use the same value. A mismatch lets small packets through and stalls large ones, so ping works and file copy hangs.
- **Overlay networks.** Tenant networks in OpenStack run inside tunnels (Geneve with OVN, or VXLAN). The tunnel header takes space, so the VM MTU is smaller than the physical one: about 50 bytes less for VXLAN and about 58 for Geneve.
- **NAT.** A router translates the source address of VMs on the way out (SNAT). A floating IP maps one public address to one VM address, both ways.
- **Firewalls.** Security groups act on each VM port and block inbound traffic by default. `firewalld` acts on the host.
- **Traffic types in a cloud.** Management, BMC, tenant (overlay), external, Ceph *public* (clients to Ceph) and Ceph *cluster* (copying between OSDs). A large cloud keeps them on separate VLANs or cards. Ceph uses TCP 3300 and 6789 for monitors and 6800 to 7300 for other daemons.

## Path of a packet from a VM to the internet

1. The VM sends the packet to its virtual network card.
2. The virtual switch on the compute node (Open vSwitch with OVN) checks the security group rules.
3. The packet goes through a tunnel to the node that holds the virtual router.
4. The router translates the source address (SNAT, or the floating IP mapping).
5. The packet leaves through the external bridge and the physical card to the upstream router.
6. The reply returns the same way, and the translation is reversed.

## Commands and how to read the output

Script: [labs/skill-03-network.sh](../labs/skill-03-network.sh). Set `TARGET=host` to test a chosen host.

| Command | What it shows | What to look for |
| --- | --- | --- |
| `ip -br address` | Interfaces and addresses | Interface `DOWN`, missing address, wrong VLAN interface |
| `ip route` | Routes | `default via` exists and is correct |
| `ip -s link` | Interface counters | Growing `errors`, `dropped`, `overrun` |
| `ss -tulpn` | Listening ports and their processes | Is the service listening, on which address (`127.0.0.1` or `0.0.0.0`)? |
| `getent hosts NAME` or `dig NAME` | Name resolution | Wrong or no answer; slow answer |
| `ping -c2 HOST` | Reachability | Loss, high delay |
| `ping -M do -s 1472 HOST` | A full 1500-byte packet, not fragmented | Works means MTU 1500 holds |
| `ping -M do -s 8972 HOST` | A full 9000-byte packet | Fails means a device on the path is below 9000 |
| `tcpdump -ni IFACE port 6789` | Packets on a port | Do requests leave? Do replies return? |
| `iperf3 -c HOST` | Throughput | Far below the link speed |
| `openssl s_client -connect HOST:443` | Certificate | Expiry date, wrong name |

## Drill: MTU mismatch

Run on a disposable VM. It builds two network namespaces joined by a virtual cable.

```bash
sudo ip netns add a; sudo ip netns add b
sudo ip link add va type veth peer name vb
sudo ip link set va netns a; sudo ip link set vb netns b
sudo ip -n a addr add 10.9.0.1/24 dev va; sudo ip -n b addr add 10.9.0.2/24 dev vb
sudo ip -n a link set va up; sudo ip -n b link set vb up
sudo ip netns exec a ping -c2 10.9.0.2                      # works
sudo ip -n a link set va mtu 9000                           # side A now sends big frames
sudo ip netns exec a ping -c2 10.9.0.2                      # small packets still work
sudo ip netns exec a ping -c2 -M do -s 4000 10.9.0.2        # large packets get no reply
sudo ip -n a link set va mtu 1500                           # fix: same MTU on both ends
sudo ip netns del a; sudo ip netns del b                    # clean up
```

Symptom: "ping works but copying a large file hangs". Command: the two pings with different sizes. Cause: MTU differs on the path. Fix: the same MTU on every hop, or a smaller value everywhere.

## Check questions

**How does a packet go from a VM to the internet?** See the path above: virtual port and security group, virtual switch, tunnel to the router node, SNAT, external bridge, physical network. Faults can sit at each hop, so test hop by hop.

**Why does ping work but a large transfer hang?** Small packets fit every link. Large ones hit a link with a smaller MTU and are dropped, often silently, so the sender waits.

**Why separate the Ceph cluster network from the public network?** Rebuilding after a failure copies a lot of data between OSDs. On its own network that traffic does not slow the clients.
