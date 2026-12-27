# Ceph failure analysis

Expected behaviour of replicated pools with `size 3`, `min_size 2` and **host** as the failure domain. Confirm each case on a lab cluster.

## Three storage hosts

| Event | PG state | Clients | Why |
| --- | --- | --- | --- |
| One OSD fails | `degraded`, then recovering if the same host has other OSDs | Served | Two copies remain on other hosts |
| One host fails | `undersized+degraded` until it returns | Served | No fourth host, so the third copy cannot be rebuilt |
| Second host fails | `inactive`; monitor quorum lost if both ran monitors | Stop | One copy is below `min_size`, and 1 of 3 monitors is no majority |

## Four or more storage hosts

| Event | PG state | Clients | Why |
| --- | --- | --- | --- |
| One host fails | `degraded`, backfilling, then `active+clean` | Served, slower | A free host takes the third copy |
| Second host fails during the rebuild | Some PGs may be `inactive` | Some I/O stops | Those PGs have only one copy left |
| Second host fails after the rebuild | Rebuilds again if space allows | Served | Three copies existed again |

## Maintenance

| Step | Command |
| --- | --- |
| Stop automatic data movement | `ceph osd set noout` |
| Work on one host only | reboot, replace parts |
| Wait until healthy | `ceph -s` shows all PGs `active+clean` |
| Restore normal behaviour | `ceph osd unset noout` |

## Space

| Level | Default | Effect |
| --- | --- | --- |
| nearfull | 85% | Warning |
| backfillfull | 90% | No backfill to that OSD |
| full | 95% | Writes stop |

Check before buying: after the loss of the biggest failure domain the cluster must stay below nearfull. `design/capacity.py` prints this figure.

## Order of investigation

1. `ceph -s`
2. `ceph health detail`
3. `ceph osd tree`: one disk, or a whole host?
4. `ceph osd df tree`: space left and balance
5. Logs of the affected daemon
