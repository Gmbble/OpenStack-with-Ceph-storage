# Skill 7. Virtualization and containers

**Why it matters.** The client's workload runs in VMs or containers. Choices here set speed, density and how a failure behaves.

## How it works

- **KVM, QEMU, libvirt.** KVM is the part of the Linux kernel that lets VMs use the CPU directly. QEMU emulates the other devices. libvirt is the management layer (`virsh`). OpenStack Nova talks to libvirt.
- **virtio.** Paravirtual network and disk drivers. They are much faster than emulated devices. A guest without virtio drivers (old Windows) is slow.
- **Hardware support.** The CPU needs virtualization extensions (`vmx` on Intel, `svm` on AMD) turned on in the BIOS. Inside a VM that is itself virtual, nested virtualization must be enabled.
- **Overcommit.** CPU can be sold above 1:1 because VMs rarely use all cores together (4:1 is a common start for general workloads). RAM should stay near 1:1, because running out of RAM means swapping or killed processes. Latency-sensitive loads get dedicated cores and NUMA placement.
- **Live migration.** Moves a running VM to another host. It needs shared storage (Ceph) or copies the disk, and a network between hosts. Used for host maintenance.
- **Containers.** Share the host kernel and use namespaces and cgroups for isolation. Lighter and faster to start than VMs, but weaker isolation. Typical split: VMs for different tenants and operating systems, containers for the applications inside.
- **Kubernetes.** Runs containers on a set of nodes. Know these objects: Pod, Deployment, Service, Ingress, ConfigMap, Secret, PersistentVolume with PersistentVolumeClaim and StorageClass (can be backed by Ceph through ceph-csi), Namespace. The control plane keeps the *desired state* and keeps correcting the real state to match it.

## Commands and how to read the output

Script: [labs/skill-07-virtualization.sh](../labs/skill-07-virtualization.sh)

| Command | What it shows | What to look for |
| --- | --- | --- |
| `lscpu \| grep -Ei 'virtualization\|hypervisor'` | CPU extensions | `VT-x` or `AMD-V`; or `Hypervisor vendor` if you are a guest |
| `ls /dev/kvm`, `lsmod \| grep kvm` | KVM available | Missing device means no hardware virtualization |
| `virsh list --all` | VMs on this host | Running, shut off, paused |
| `virsh dominfo NAME`, `virsh domblklist NAME`, `virsh domiflist NAME` | One VM's CPU, RAM, disks, networks | Disk bus (`virtio`), network model |
| `virsh nodeinfo`, `virsh nodememstats` | Host totals | Compare with the sum of VM sizes |
| `virsh migrate --live NAME qemu+ssh://HOST2/system` | Live migration | Needs shared storage |
| `kubectl get nodes,pods -A -o wide` | Cluster state | `NotReady` nodes, `CrashLoopBackOff` pods |
| `kubectl describe pod NAME` | Events | Image pull errors, scheduling failures, probe failures |
| `kubectl logs NAME --previous` | Log of the crashed container | First error before the crash |

## Drill: Kubernetes pod in CrashLoopBackOff

Run on a lab cluster (kind or minikube).

```bash
kubectl create deployment bad --image=busybox -- sh -c 'echo start; exit 1'
kubectl get pods                       # STATUS: CrashLoopBackOff
kubectl describe pod -l app=bad        # Events: Back-off restarting failed container
kubectl logs -l app=bad --previous     # "start", then the exit
kubectl set image deployment/bad busybox=busybox   # still failing: command is the problem
kubectl delete deployment bad
```

Reading it: *Pending* means no node can take it (resources, labels, volumes). *ImagePullBackOff* means the image name or registry access is wrong. *CrashLoopBackOff* means the container starts and exits: read the previous log, the exit code (137 is killed, often out of memory), and the probes.

## Check questions

**VM or container for this workload?** VM when you need a different operating system or kernel, strong isolation between customers, or a lift-and-shift of an existing server. Container for stateless services that need fast start and dense packing. Many clouds run containers *inside* VMs.

**Why not overcommit RAM like CPU?** CPU time is shared in small slices and an idle core costs nothing. Memory is held. When it runs out, the host swaps (everything slows) or the OOM killer stops a process, perhaps a whole VM.

**What does live migration need?** A network path between hosts with enough bandwidth, compatible CPUs, and either shared storage or a disk copy. The VM is paused for a very short time at the end.
