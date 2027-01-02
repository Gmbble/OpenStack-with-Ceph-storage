# Lab 05. Connect OpenStack (DevStack) to Ceph

**Why.** This is the core of the repo: Glance stores images in Ceph, Cinder creates volumes in Ceph, Nova can keep VM disks in Ceph. Proof that it works is a volume visible both in OpenStack and in `rbd`, and a volume cloned from an image without copying data.

**Method.** By hand, service by service, not with `devstack-plugin-ceph`, so that each setting is understood and DevStack stays clean. Every config file is backed up first.

**Where.** `devstack01`. **Needs** lab 04 finished (healthy cluster, pools, users, files in `/tmp` on the Ceph VM).
**Results.** `results/05-connection-notes.md`. Never commit keyrings, `/etc/ceph/*`, or `local.conf`.

Variables used everywhere (edit the first three lines once per terminal):

```bash
CEPH_IP=192.168.122.50      # EDIT: address of the Ceph VM (hostname -I there)
CEPH_USER=lab               # EDIT: your login on the Ceph VM
STACK_USER=$(whoami)        # the user that runs the DevStack services (the one that installed DevStack)
cd /opt/stack/devstack && source openrc admin admin
```

## Part 1. Can devstack01 reach Ceph? Install the client

```bash
nc -zv $CEPH_IP 3300; nc -zv $CEPH_IP 6789     # both "succeeded": the Ceph monitor ports
sudo apt update && sudo apt install -y ceph-common python3-rados python3-rbd crudini   # rbd tool, Python bindings for the drivers, config editor
```

If the ports are closed, on the Ceph VM: `sudo firewall-cmd --permanent --add-service=ceph-mon --add-service=ceph && sudo firewall-cmd --reload`.
The Ubuntu client is older than the cluster; this works for RBD. If it does not, save the error.

## Part 2. Copy the config and keys

```bash
sudo mkdir -p /etc/ceph
scp $CEPH_USER@$CEPH_IP:/tmp/ceph.conf /tmp/                       # the three files made in lab 04, part 4
scp $CEPH_USER@$CEPH_IP:/tmp/ceph.client.glance.keyring /tmp/
scp $CEPH_USER@$CEPH_IP:/tmp/ceph.client.cinder.keyring /tmp/
sudo mv /tmp/ceph.conf /tmp/ceph.client.*.keyring /etc/ceph/
sudo chown $STACK_USER:$STACK_USER /etc/ceph/ceph.client.*.keyring   # the services run as this user and must read them
sudo chmod 640 /etc/ceph/ceph.client.*.keyring
ssh $CEPH_USER@$CEPH_IP 'sudo rm -f /tmp/ceph.conf /tmp/ceph.client.*.keyring'   # remove the secrets from /tmp on the Ceph VM
```

## Part 3. Proof that the users work, before touching OpenStack

```bash
rbd -p images ls  --id glance     # empty list is fine; an error means keys, network or caps are wrong
rbd -p volumes ls --id cinder
rbd -p vms ls     --id cinder
```

Stop here if the first three fail. Fix this before any service edit.

## Part 4. Glance: store images in Ceph

DevStack's Glance uses the multi-store format (`enabled_backends`). Keep the existing file store (existing images live there) and add `ceph`:

```bash
sudo cp -a /etc/glance/glance-api.conf /etc/glance/glance-api.conf.bak-lab   # backup
OLD=$(crudini --get /etc/glance/glance-api.conf DEFAULT enabled_backends); echo "current: $OLD"
# If it printed nothing, stop: your Glance is not multi-store; send me the output of: grep -n 'stores\|backend' /etc/glance/glance-api.conf
sudo crudini --set /etc/glance/glance-api.conf DEFAULT enabled_backends "$OLD,ceph:rbd"   # run ONCE
sudo crudini --set /etc/glance/glance-api.conf DEFAULT show_image_direct_url True          # lets Cinder/Nova clone images instead of copying (lab only: exposes backend location)
sudo crudini --set /etc/glance/glance-api.conf glance_store default_backend ceph
sudo crudini --set /etc/glance/glance-api.conf ceph store_description "Ceph RBD store"
sudo crudini --set /etc/glance/glance-api.conf ceph rbd_store_pool images
sudo crudini --set /etc/glance/glance-api.conf ceph rbd_store_user glance
sudo crudini --set /etc/glance/glance-api.conf ceph rbd_store_ceph_conf /etc/ceph/ceph.conf
sudo crudini --set /etc/glance/glance-api.conf ceph rbd_store_chunk_size 8
sudo systemctl restart devstack@g-api && sleep 5 && systemctl is-active devstack@g-api   # expect: active
openstack image list -c Name -c Status       # old images must still be listed
```

If `g-api` does not start: `journalctl -u devstack@g-api -n 30 --no-pager`. To undo: copy the `.bak-lab` file back and restart.

## Part 5. Cinder: a Ceph backend and a volume type

```bash
sudo cp -a /etc/cinder/cinder.conf /etc/cinder/cinder.conf.bak-lab
UUID=$(uuidgen); echo $UUID > ~/ceph-secret-uuid.txt     # the libvirt secret id, also used by Nova in Part 6 (not a secret itself)
OLDB=$(crudini --get /etc/cinder/cinder.conf DEFAULT enabled_backends); echo "current: $OLDB"
sudo crudini --set /etc/cinder/cinder.conf DEFAULT enabled_backends "$OLDB,ceph"    # run ONCE: keeps the existing LVM backend
sudo crudini --set /etc/cinder/cinder.conf ceph volume_driver cinder.volume.drivers.rbd.RBDDriver
sudo crudini --set /etc/cinder/cinder.conf ceph volume_backend_name ceph
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_pool volumes
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_user cinder
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_ceph_conf /etc/ceph/ceph.conf
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_secret_uuid "$UUID"
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_flatten_volume_from_snapshot false
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_max_clone_depth 5
sudo crudini --set /etc/cinder/cinder.conf ceph rbd_store_chunk_size 4
sudo crudini --set /etc/cinder/cinder.conf ceph rados_connect_timeout -1
sudo systemctl restart devstack@c-vol && sleep 8
openstack volume service list                              # expect a new row devstack01@ceph, State up
openstack volume type create ceph --property volume_backend_name=ceph   # volumes of type "ceph" go to this backend
```

## Part 6. Nova: libvirt secret and VM disks in Ceph

The hypervisor needs the `client.cinder` key to attach RBD disks. The key goes into libvirt without being printed:

```bash
UUID=$(cat ~/ceph-secret-uuid.txt)
cat > /tmp/secret.xml <<EOF
<secret ephemeral='no' private='no'>
  <uuid>$UUID</uuid>
  <usage type='ceph'><name>client.cinder secret</name></usage>
</secret>
EOF
sudo virsh secret-define --file /tmp/secret.xml
sudo virsh secret-set-value --secret $UUID --base64 "$(sudo awk '/key = /{print $3}' /etc/ceph/ceph.client.cinder.keyring)"
rm -f /tmp/secret.xml
sudo virsh secret-list                                    # the UUID is listed

sudo cp -a /etc/nova/nova-cpu.conf /etc/nova/nova-cpu.conf.bak-lab
sudo crudini --set /etc/nova/nova-cpu.conf libvirt images_type rbd
sudo crudini --set /etc/nova/nova-cpu.conf libvirt images_rbd_pool vms
sudo crudini --set /etc/nova/nova-cpu.conf libvirt images_rbd_ceph_conf /etc/ceph/ceph.conf
sudo crudini --set /etc/nova/nova-cpu.conf libvirt rbd_user cinder
sudo crudini --set /etc/nova/nova-cpu.conf libvirt rbd_secret_uuid "$UUID"
sudo systemctl restart devstack@n-cpu && sleep 8
openstack compute service list                            # nova-compute: enabled, up
```

## Part 7. Proofs

```bash
# 1. Image into Ceph. Raw format, so clones are possible.
IMG=$(ls /opt/stack/devstack/files/cirros-*-disk.img | head -1); echo $IMG     # the cirros image DevStack downloaded
qemu-img convert -f qcow2 -O raw "$IMG" /tmp/cirros.raw
openstack image create --file /tmp/cirros.raw --disk-format raw --container-format bare --public cirros-raw-ceph
rbd -p images ls --id glance                              # the image id appears in Ceph

# 2. Empty volume in Ceph.
openstack volume create --size 1 --type ceph ceph-vol1
openstack volume list -c Name -c Status -c Size           # status: available
rbd -p volumes ls --id cinder                             # volume-<id>: the same volume seen from Ceph

# 3. Volume from the image: a copy-on-write clone, not a copy.
openstack volume create --size 1 --type ceph --image cirros-raw-ceph ceph-boot1
sleep 15; VOL=$(openstack volume show ceph-boot1 -c id -f value)
rbd -p volumes info volume-$VOL --id cinder | grep -E 'size|parent'   # "parent: images/..." proves the clone

# 4. VM that boots from that volume.
openstack server create --volume ceph-boot1 --flavor cirros256 --network private --wait ceph-vm1
openstack server show ceph-vm1 -c status -c fault
rbd -p volumes du --id cinder                             # used space per volume: the clone is small
```

## Part 8. If something fails

| Symptom | Where to look |
| --- | --- |
| Image upload fails | `journalctl -u devstack@g-api -n 50 --no-pager` |
| Volume stays `creating` or `error` | `journalctl -u devstack@c-vol -n 50 --no-pager`; `openstack volume service list` |
| Server `ERROR` on boot | `openstack server show ceph-vm1 -c fault`; `journalctl -u devstack@n-cpu -n 50 --no-pager` |
| `rbd` says permission denied | wrong user or caps: repeat lab 04 part 3; check file owner of the keyring |
| Time out to monitors | network or firewall, Part 1; also compare clocks: `chronyc tracking` on both VMs |

Save every error text in `results/05-connection-notes.md` with the part number. A failed run with the error is a valid result.

## Answer in your own words

1. Why are Glance, Cinder and Nova separate Ceph clients with separate keys?
2. What does `parent: images/...` on a volume prove, and why is it fast and small?
3. What happens to running VMs if the Ceph cluster loses its monitors, and why?
4. Why is a second pool in the same Ceph cluster not a backup?
