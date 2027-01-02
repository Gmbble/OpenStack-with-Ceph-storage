# Lab 04. Ceph cluster: check it, prepare pools and users for OpenStack

**Why.** Before OpenStack can use Ceph, the cluster must be healthy, have pools for images, volumes and VM disks, and have separate users (cephx) with limited rights. This is also the first thing a client asks: "is the storage healthy, and who can touch what?"

**Where.** On the Ceph VM (Fedora, cephadm). All `ceph` commands run through `sudo cephadm shell -- ...`.
**Results.** Paste each part's output into `results/04-ceph-notes.md`. Never commit keyrings or keys.

## Part 1. Is the cluster healthy?

```bash
sudo cephadm shell -- ceph -s                  # want: HEALTH_OK, mon in quorum, osd N up N in, pgs active+clean
sudo cephadm shell -- ceph health detail       # if not OK: each line names the object (OSD, pool, PG)
sudo cephadm shell -- ceph osd tree            # hosts and OSDs: up or down
sudo cephadm shell -- ceph osd df tree         # fill per OSD: column %USE
sudo cephadm shell -- ceph df                  # space per pool
```

**Single-host lab note.** With one Ceph host and the default rule (`3 copies, each on a different host`), PGs stay `undersized`. Check the rule and the pools:

```bash
sudo cephadm shell -- ceph osd crush rule dump | grep -E '"rule_name"|"type"'   # type host = one copy per host
sudo cephadm shell -- ceph osd pool ls detail                                    # size, min_size, crush_rule per pool
```

If PGs are undersized only because there is one host, use a lab rule with failure domain `osd` (production keeps `host`; say so in `design/ceph-failure-analysis.md`):

```bash
sudo cephadm shell -- ceph osd crush rule create-replicated lab-osd default osd   # failure domain = disk, LAB ONLY
# then for each pool that is stuck:  ceph osd pool set POOLNAME crush_rule lab-osd
```

## Part 2. Pools for OpenStack

```bash
sudo cephadm shell -- ceph osd pool ls        # which pools exist already?
for p in images volumes vms backups; do       # creating an existing pool is harmless: Ceph says "already exists"
  sudo cephadm shell -- ceph osd pool create $p
done
for p in images volumes vms backups; do
  sudo cephadm shell -- rbd pool init $p      # mark the pool for RBD use
done
sudo cephadm shell -- ceph osd pool ls detail | grep -E 'images|volumes|vms|backups'
sudo cephadm shell -- ceph -s                 # back to HEALTH_OK and active+clean before going on
```

| Pool | Used by |
| --- | --- |
| `images` | Glance (VM images) |
| `volumes` | Cinder (block volumes) |
| `vms` | Nova (VM disks, optional) |
| `backups` | Cinder backup (not used yet; same cluster is not a real backup) |

## Part 3. One user per service, each limited to its pools

These commands are from the Ceph documentation "Block Devices and OpenStack".

```bash
sudo cephadm shell -- ceph auth get-or-create client.glance \
  mon 'profile rbd' osd 'profile rbd pool=images' mgr 'profile rbd pool=images'
sudo cephadm shell -- ceph auth get-or-create client.cinder \
  mon 'profile rbd' osd 'profile rbd pool=volumes, profile rbd pool=vms, profile rbd-read-only pool=images' \
  mgr 'profile rbd pool=volumes, profile rbd pool=vms'
sudo cephadm shell -- ceph auth ls | grep -E '^client\.(glance|cinder)'    # names only: do not paste the keys
```

`ceph auth get-or-create` prints the key. Do not copy that output into the repo or into notes.

## Part 4. Make the files OpenStack will need (copied in lab 05)

```bash
sudo cephadm shell -- ceph config generate-minimal-conf | sudo tee /tmp/ceph.conf >/dev/null     # small ceph.conf: monitor addresses and fsid
sudo cephadm shell -- ceph auth get client.glance | sudo tee /tmp/ceph.client.glance.keyring >/dev/null
sudo cephadm shell -- ceph auth get client.cinder | sudo tee /tmp/ceph.client.cinder.keyring >/dev/null
ls -l /tmp/ceph.conf /tmp/ceph.client.*.keyring       # these hold secrets: deleted after copying in lab 05
hostname -I                                           # the address DevStack will connect to: note it as CEPH_IP
```

## Answer in your own words

1. Why does each OpenStack service get its own cephx user?
2. What does `HEALTH_OK` with `active+clean` on every PG tell a client, and what does `undersized` tell you?
3. Why is `backups` in the same cluster not a real backup?
