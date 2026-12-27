# Skill 9. Monitoring and incident work

**Why it matters.** A cloud that nobody watches fails first and is noticed by the client. Monitoring turns surprises into tickets with a time to react.

## How it works

- **Three kinds of signals.** Metrics (numbers over time), logs (events), traces (a request across services). Metrics tell you *that* something is wrong, logs tell you *why*.
- **Prometheus.** Collects metrics by scraping HTTP endpoints. `node_exporter` gives host metrics. Ceph MGR has a Prometheus module. Query language: PromQL. Grafana draws the graphs. Alertmanager sends alerts.
- **Logs.** Central search (OpenSearch or similar) so one request ID can be followed across servers.
- **What to alert on.** Alerts must be about symptoms and about running out of time: disk will be full in 24 hours, a service is down, a Ceph warning, a certificate expires in 14 days. Do not alert on every spike. Too many alerts teach people to ignore them.
- **Four golden signals.** Latency, traffic, errors, saturation (how full).
- **SLA arithmetic.** 99.9% a month allows about 43.8 minutes of downtime; 99.95% about 21.9 minutes; 99.99% about 4.4 minutes.
- **Incident routine.** 1) Confirm and state impact. 2) Mitigate first (restore service), find the root cause second. 3) Communicate on a fixed rhythm. 4) Collect evidence (commands and times). 5) Write a post-mortem: timeline, cause, what worked, what did not, actions with owners. No blame on people, look at process.

## PromQL examples

```promql
# Free disk below 10%
node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes < 0.10

# Disk predicted to be full within 24 hours (based on the last 6 hours)
predict_linear(node_filesystem_avail_bytes[6h], 24*3600) < 0

# Memory available below 10%
node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes < 0.10

# Network errors in the last 5 minutes
rate(node_network_receive_errs_total[5m]) > 0

# Ceph: health is not OK (0 OK, 1 warn, 2 error)
ceph_health_status > 0

# Ceph: OSDs that are down
count(ceph_osd_up == 0)
```

These are written from the metric names of `node_exporter` and the Ceph MGR module; check the names on your own exporter version before use.

## Commands and how to read the output

Script: [labs/skill-09-monitoring.sh](../labs/skill-09-monitoring.sh)

| Command | What it shows | What to look for |
| --- | --- | --- |
| `uptime` | Load averages | Load above the number of cores |
| `vmstat 1 5` | CPU, memory, swap, I/O wait | `si`/`so` above 0 (swapping), `wa` high (waiting for disk) |
| `iostat -x 1 3` | Disk load | `%util`, `await` |
| `ss -s` | Connection summary | Large numbers of `TIME-WAIT` or `SYN-RECV` |
| `systemctl is-active prometheus node_exporter grafana-server` | Monitoring services | Anything not `active` |
| `curl -s localhost:9100/metrics \| head` | Exporter output | Metrics exist |
| `curl -s localhost:9090/api/v1/targets` | Prometheus targets | `health: up` for each |

## Drill: disk fills up at night

Run on a disposable VM.

```bash
sudo fallocate -l 20G /var/tmp/bigfile       # simulate growth (keep it smaller than the free space)
df -h /var/tmp                                # symptom
sudo du -xh /var --max-depth=2 | sort -h | tail   # find the biggest folder
df -i /var/tmp                                # rule out inodes
sudo lsof +L1 | head                          # deleted files still held open by a process
sudo rm /var/tmp/bigfile
```

Reasoning to show: a deleted file that a process still holds open does not free space until the process closes it (`lsof +L1`), which is why `df` and `du` disagree. Fix and prevention: a rotation rule, a limit on the journal (`journalctl --vacuum-size=500M`), and an alert that fires well before 100%.

## Check questions

**An alert says disk 92% on a Ceph monitor. What do you do?** Check what grows (`du`), usually logs or the monitor database (`/var/lib/ceph/...`). A monitor database can grow large when the cluster is unhealthy, because it keeps old maps until PGs are clean. Fix the health problem, compact the database, and free space. Do not delete files inside the monitor directory by hand.

**Why alert on prediction instead of a fixed percentage?** 90% of a 100 TB disk is a lot of time; 90% of a 20 GB disk is minutes. A prediction measures time to act.

**What goes into a post-mortem?** What the clients saw, a timeline with times, the cause, why it was not found earlier, what was done, and actions with owners and dates.
