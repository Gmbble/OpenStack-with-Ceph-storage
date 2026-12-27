# Skill 2. Linux, services and logs

**Why it matters.** OpenStack and Ceph are sets of services on Linux. Most faults first show up as a stopped service, a full disk, a wrong clock or a security policy that blocks something.

## How it works

- **Boot chain.** Firmware, boot loader, kernel, initramfs, then `systemd` as process 1. systemd starts *units* (services, timers, mounts) in an order set by `After=`, `Requires=` and targets such as `multi-user.target` and `network-online.target`.
- **Logs.** The kernel ring buffer (`dmesg`) and the systemd journal (`journalctl`) hold most messages. The journal is kept after a reboot only if `/var/log/journal` exists.
- **Memory.** Linux uses spare memory as page cache, so *free* memory is low on a healthy server. The column to read is *available*. When memory really runs out, the kernel OOM killer stops a process, and the `dmesg` log names it.
- **Disks.** A disk can be full in two ways: no free blocks (`df -h`) or no free inodes (`df -i`).
- **SELinux.** Every file, process and port has a label. A rule says which process label may touch which label. A denial is logged as an AVC message. Wrong behaviour is fixed with a label or a boolean, not by switching SELinux off.
- **Time.** `chronyd` keeps the clock right. Wrong time breaks token validity, TLS certificates and log order. Ceph monitors raise a clock-skew warning when clocks differ by more than 0.05 seconds by default.

## Commands and how to read the output

Script: [labs/skill-02-linux.sh](../labs/skill-02-linux.sh)

| Command | What it shows | What to look for |
| --- | --- | --- |
| `systemctl --failed` | Units that failed | Any entry; then `systemctl status NAME` |
| `systemctl status NAME` | State, last log lines, main process | `Active: failed`, exit code, `Loaded ... disabled` |
| `systemctl is-enabled NAME` | Starts at boot? | `disabled` explains "works until reboot" |
| `journalctl -u NAME -b` | Log of one service since boot | First error, not the last one |
| `journalctl -p err -b` | All errors since boot | Repeating messages and their timestamps |
| `systemd-analyze blame` | Slow boot steps | A unit waiting for a network or a disk |
| `dmesg -T \| grep -Ei 'oom\|i/o error'` | Kernel problems | Killed process, disk errors |
| `free -h` | Memory | `available`, swap use |
| `df -h`, `df -i` | Space and inodes | Anything above 90% |
| `ps aux --sort=-%mem \| head` | Biggest memory users | One process growing |
| `chronyc tracking` | Clock offset | `System time` offset above a few milliseconds |
| `getenforce`, `ausearch -m avc -ts recent` | SELinux mode and recent denials | `denied { name_bind }` and the process and port named |

## Drill: SELinux blocks a web server on a new port

Run on a disposable Fedora or RHEL-family VM.

```bash
sudo dnf install -y nginx policycoreutils-python-utils
sudo tee /etc/nginx/conf.d/lab.conf <<'EOF'
server { listen 8765; location / { return 200 "ok\n"; } }
EOF
sudo systemctl restart nginx        # fails
```

| Step | Command | What you see |
| --- | --- | --- |
| Symptom | `systemctl status nginx` | `failed` |
| Reason in the service log | `journalctl -xeu nginx` | `bind() to 0.0.0.0:8765 failed (13: Permission denied)` |
| Reason in the policy log | `sudo ausearch -m avc -ts recent` | A `name_bind` denial for the web server process on port 8765 |
| Cause | `sudo semanage port -l \| grep http_port_t` | Port 8765 is not in the allowed web ports |
| Fix | `sudo semanage port -a -t http_port_t -p tcp 8765` | The label is added |
| Check | `sudo systemctl restart nginx && curl localhost:8765` | `ok` |

Wrong fixes to avoid: `setenforce 0` hides the problem, and the next reboot or update brings it back in another place.

## Check questions

**A service fails after a reboot. Where is the reason?** `systemctl status NAME` for the state, `journalctl -u NAME -b` for the log of this boot. Then check whether it is enabled, whether it starts before something it needs (network, a mount, a database), whether a file path or permission changed, and whether SELinux logged a denial.

**Why is free RAM low on a healthy server?** The kernel uses spare memory as page cache and gives it back when a program needs it. The `available` column, not `free`, shows how much a new program can get. Trouble is low `available` plus swap use or OOM messages.

**Why does a wrong clock matter in a cluster?** Tokens and certificates have validity times, logs from several servers must line up, and Ceph monitors compare clocks and warn on a difference above 0.05 seconds.
