# Lab 05 results: OpenStack to Ceph

Date: ____  Host: devstack01. Paste real output only. No keys, no passwords.

| Part | Check | Result (ok / error text) |
| --- | --- | --- |
| 1 | Ports 3300 and 6789 reachable | |
| 3 | `rbd ... --id glance` and `--id cinder` work | |
| 4 | `g-api` active, old images still listed | |
| 5 | `volume service list` shows `devstack01@ceph` up | |
| 6 | `compute service list` nova-compute up | |
| 7.1 | Image id visible in `rbd -p images ls` | |
| 7.2 | Volume id visible in `rbd -p volumes ls` | |
| 7.3 | `rbd info` shows `parent: images/...` | |
| 7.4 | VM `ceph-vm1` ACTIVE | |

## Output of the proofs

```
(part 7.2: openstack volume list, rbd -p volumes ls)
```

```
(part 7.3: rbd info ... | grep parent)
```

## Errors and fixes

## Answers

1.
2.
3.
4.
