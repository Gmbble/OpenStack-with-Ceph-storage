# Skill 4. Storage and backup

**Why it matters.** The client's data lives here. The design must answer three separate questions: how much space, how fast, and how safe.

## How it works

| Type | What it is | Examples |
| --- | --- | --- |
| Block | A raw disk the VM formats itself | Cinder volume, RBD image, iSCSI LUN, LVM volume |
| File | A shared folder with names and permissions | NFS, CephFS |
| Object | Items stored by key over HTTP | S3, Swift, Ceph RGW |

- **LVM.** Physical volumes (PV) join into a volume group (VG). Logical volumes (LV) are cut from it and can grow while mounted: `lvextend -r -L +10G /dev/vg/lv` grows the volume and the file system together.
- **Speed has three numbers.** IOPS is operations per second. Throughput is bytes per second, which equals IOPS multiplied by block size. Latency is the time of one operation. A database cares about latency and IOPS, a backup about throughput. Read the slow tail (p99), not only the average.
- **Cache.** Linux caches reads in memory. A test without `direct=1` measures memory, not the disk.
- **Protection is not one thing.**

| Method | Protects against | Does not protect against |
| --- | --- | --- |
| RAID or replication | A failed disk or server | Deleted or damaged data, ransomware, site loss |
| Snapshot | Quick undo of a change | Loss of the storage itself |
| Backup on other storage | Deleted data, damage, loss of the system | Only as good as the last tested restore |
| Second site | Loss of the whole site | Costs a second set of hardware |

- **RPO and RTO.** RPO is how much data may be lost, in time (backup every 24 hours means up to 24 hours lost). RTO is how long recovery may take. Both set the price of the design.

## Commands and how to read the output

Script: [labs/skill-04-storage.sh](../labs/skill-04-storage.sh). Set `RUN_FIO=1` to include the fio test.

| Command | What it shows | What to look for |
| --- | --- | --- |
| `lsblk -f` | Disks, partitions, file systems, mount points | Unmounted disk, wrong type |
| `df -hT`, `df -i` | Space and inodes | Above 90% |
| `pvs`, `vgs`, `lvs` | LVM layout | Free space in the VG (`VFree`) before you extend |
| `cat /proc/mdstat` | Software RAID state | `[UU]` is healthy, `[U_]` is degraded |
| `iostat -x 1 3` | Per-disk load | `%util` near 100, high `await` |
| `smartctl -H -A /dev/sdX` | Disk health | Reallocated or pending sectors |
| `fio --direct=1 ...` | Real disk speed | IOPS, and the p99 and p99.9 latency lines |

## Drill 1: RAID 1 loses a disk

Run on a disposable VM. It uses files as disks.

```bash
for i in 1 2; do truncate -s 10G /tmp/d$i.img; done
L1=$(sudo losetup -f --show /tmp/d1.img); L2=$(sudo losetup -f --show /tmp/d2.img)
sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 $L1 $L2
sudo mkfs.ext4 /dev/md0 && sudo mount /dev/md0 /mnt
echo important | sudo tee /mnt/file.txt
sudo mdadm /dev/md0 --fail $L2      # simulate a failure
cat /proc/mdstat                    # shows [U_]: degraded, data still readable
cat /mnt/file.txt
sudo mdadm /dev/md0 --remove $L2
truncate -s 10G /tmp/d3.img; L3=$(sudo losetup -f --show /tmp/d3.img)
sudo mdadm /dev/md0 --add $L3       # rebuild starts; watch /proc/mdstat
```

Lesson: the service kept running while degraded. During the rebuild the array has no spare protection, so a second failure now loses data.

## Drill 2: restore test

```bash
tar czf /tmp/backup.tgz -C /mnt .       # backup
sudo rm /mnt/file.txt                   # the mistake RAID cannot undo
mkdir /tmp/restore && tar xzf /tmp/backup.tgz -C /tmp/restore
diff -r /tmp/restore /mnt && echo same  # compare; here it shows the deleted file differs
cat /tmp/restore/file.txt
```

A backup counts only after a restore has been tried and compared.

## Check questions

**Why can a fast disk still give a slow application?** The disk may be fine while latency comes from elsewhere: a network between the application and a remote disk, a queue depth of one, a write that waits for the disk to confirm each small write, a full cache, or CPU. Measure latency percentiles at the application, then at the disk.

**Why is RAID or three-copy replication not a backup?** They keep several live copies of the same data. A deletion or corruption is applied to all copies at once.

**How do IOPS and throughput relate?** Throughput is IOPS times block size. 10,000 IOPS at 4 KB is about 40 MB/s. 1,000 IOPS at 1 MB is about 1 GB/s. A disk can be strong in one and weak in the other.
