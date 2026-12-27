# Skill 5. Ceph

**Why it matters.** Ceph is the storage under the cloud: images, VM disks, backups and S3 objects. When it is unhealthy, every VM feels it.

## How it works

| Daemon | Job |
| --- | --- |
| MON | Keeps the cluster map. Needs a **majority** to work: 3 monitors survive 1 loss, 5 survive 2. |
| MGR | Statistics, dashboard, modules (Prometheus endpoint). |
| OSD | One per disk. Stores data, copies it, rebuilds it. |
| MDS | Metadata for CephFS (shared file system). |
| RGW | S3 and Swift gateway (object storage). |

- **Pools and PGs.** Data goes into a *pool*. A pool is split into *placement groups* (PGs). Each PG is placed on several OSDs. The client calculates the place with the CRUSH algorithm, so there is no central lookup that can become a bottleneck.
- **CRUSH and failure domains.** The CRUSH map describes disks, hosts, racks. A rule says "three copies, each on a different host". A copy on a different *host* survives a host loss. A copy on different disks of one host does not.
- **Copies.** `size 3` keeps three copies. `min_size 2` means a PG accepts I/O while at least two copies are available. Below `min_size` the PG stops (`inactive`) to protect data.
- **Erasure coding.** Splits data into k pieces plus m parity pieces. It uses less space than three copies (for example k=4, m=2 uses 1.5 times the data), but needs more CPU and more hosts. Good for object storage and backup, less good for fast block disks.
- **Space.** Usable space is roughly raw space divided by the number of copies, and less than that in practice. Thresholds: *nearfull* 85%, *backfillfull* 90%, *full* 95%. At *full* the cluster stops writes. One OSD that is much fuller than the others reaches the limit first, so watch `ceph osd df` (column `%USE`, and `VAR`).
- **After a failure.** An OSD that stops is marked *down* at once. After `mon_osd_down_out_interval` (10 minutes by default) it is marked *out* and the cluster starts to copy its data elsewhere. During planned maintenance run `ceph osd set noout`, and unset it afterwards.
- **Networks.** *Public* network for clients and monitors, *cluster* network for replication between OSDs.
- **With OpenStack.** Pools `images`, `volumes`, `backups`, `vms`. Separate cephx users for Glance, Cinder and Nova, each limited to its own pools. If the images are in *raw* format, new VM disks are copy-on-write clones: creation takes seconds and uses little space. A backup pool in the same cluster does not protect against the loss of that cluster.

## Commands and how to read the output

Scripts: [labs/skill-05-ceph.sh](../labs/skill-05-ceph.sh) and [labs/skill-05-ceph-openstack.sh](../labs/skill-05-ceph-openstack.sh). Run it on a Ceph admin node; `labs/setup-ceph-lab.sh` builds a lab cluster.

| Command | What it shows | What to look for |
| --- | --- | --- |
| `ceph -s` | Health, monitors, OSD counts, PG states, client I/O | `HEALTH_OK`, `mon: ... quorum`, `osd: N up, N in`, all PGs `active+clean` |
| `ceph health detail` | The reasons for a warning | Each line names the object (OSD, pool, monitor) |
| `ceph osd tree` | Hosts and OSDs, up/down, weight | A host with all OSDs down means a host problem, not a disk problem |
| `ceph osd df tree` | Fill per OSD | Highest `%USE`; large `VAR` means unbalanced |
| `ceph df` | Space per pool | `MAX AVAIL` is what clients can still write |
| `ceph osd pool ls detail` | Pool settings | `size`, `min_size`, `crush_rule`, `pg_num` |
| `ceph pg stat`, `ceph pg dump_stuck` | PG states | `inactive`, `degraded`, `undersized`, `remapped`, `backfilling` |
| `ceph osd crush rule dump` | Failure domain | `type: host` in the choose step |
| `ceph quorum_status` | Which MONs are in quorum | Fewer than a majority listed |
| `ceph config get mon mon_clock_drift_allowed` | Allowed clock difference | 0.05 s by default |

Reading the status words:

- `degraded`: some copies are missing, data is still served.
- `undersized`: fewer copies than `size`.
- `remapped` and `backfilling`: data is moving to a new place.
- `inactive`: not enough copies for `min_size`. Clients wait. This is the serious one.

## Drill: failures on a lab cluster

Run only on a disposable lab cluster. The scenarios and the expected results are in [design/ceph-failure-analysis.md](../design/ceph-failure-analysis.md). Order of work for each: `ceph -s`, `ceph health detail`, `ceph osd tree`, then decide.

## Check questions

**What happens when one OSD fails? When a whole host fails?** The OSD is marked down, then out after the interval. PGs that had a copy on it become degraded and are rebuilt on other OSDs. With a host failure domain and enough other hosts, the same happens for the whole host. With only three hosts, there is no place to rebuild (each copy needs a separate host), so PGs stay degraded until the host returns, but data is served because two copies remain (`min_size 2`).

**Why are three monitors the minimum?** They vote. A majority must agree, so two of three keep working. With two monitors, one loss stops the cluster.

**What is a PG and why not put every object on its own?** A PG groups many objects so the cluster tracks thousands of groups instead of millions of objects. Too few PGs gives uneven fill, too many costs memory. The autoscaler adjusts `pg_num`.
