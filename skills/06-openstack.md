# Skill 6. OpenStack

**Why it matters.** OpenStack turns servers, network and storage into a self-service cloud. Knowing which service does what shows where to look when a client says "my VM does not start".

## How it works

| Service | Job |
| --- | --- |
| Keystone | Identity: users, projects, roles, tokens, service catalog |
| Nova | Compute: creates and controls VMs |
| Placement | Tracks resources (CPU, RAM, disk) per host for the scheduler |
| Neutron | Networks, subnets, routers, floating IPs, security groups |
| Glance | Images |
| Cinder | Block volumes |
| Horizon | Web interface |
| Heat | Templates for whole stacks |
| Ironic | Bare metal servers |
| Message queue and database | RabbitMQ carries requests between services; the database keeps state |

**Control plane and data plane.** The API services, queue and database are the control plane. Running VMs are the data plane. If the control plane is down, running VMs keep running, but nobody can create, delete or change anything.

**What happens when a client creates a VM.**

1. The client authenticates at Keystone and gets a token.
2. The Nova API checks the token and quota, and stores the request.
3. The scheduler asks Placement for hosts with enough resources and picks one.
4. The conductor sends the job to that compute node through the queue.
5. The compute node asks Glance for the image (or Cinder for the boot volume) and Neutron for a network port.
6. The hypervisor (KVM through libvirt) starts the VM. The port is wired to the virtual switch.
7. The VM gets its address through DHCP and its settings through the metadata service.

Each request has a **request ID**. Search that ID in the logs of every service to follow it.

**Client-facing errors.**

- `401 Unauthorized`: who are you? The token is missing, expired or wrong.
- `403 Forbidden`: I know who you are, but your role does not allow it.
- `No valid host was found`: the scheduler had no host with enough free resources, or a filter rejected all of them (zone, flavour, image property, quota on the host).
- `Quota exceeded`: the project limit, not the cloud capacity.
- VM in `ERROR` right after creation: read `openstack server show ID` and its `fault` field.

## Commands and how to read the output

Script: [labs/skill-06-openstack.sh](../labs/skill-06-openstack.sh). Load the credentials file first; `labs/setup-openstack-lab.sh` builds a lab cloud.

| Command | What it shows | What to look for |
| --- | --- | --- |
| `openstack catalog list` | Services and endpoint URLs | Missing service, wrong address |
| `openstack service list`, `openstack compute service list` | Service status | `State down` on a compute or scheduler |
| `openstack hypervisor list`, `openstack hypervisor show NAME` | Host resources | Free RAM and vCPU; `status` and `state` |
| `openstack server list --all-projects` | VMs | `ERROR` status |
| `openstack server show ID` | One VM | `fault` message, host, flavour, volumes |
| `openstack network agent list` | Neutron agents | `Alive` is `:-)`, anything else is a problem |
| `openstack volume service list` | Cinder services | State down |
| `openstack quota show PROJECT` | Limits | Used against limit |
| `openstack resource provider list`, `openstack resource provider usage show ID` | Placement view | Does it match the hypervisor numbers? |

Logs: on a package install `/var/log/nova/`, `/var/log/neutron/` and so on. On a container-based install use the container logs. Search the request ID first, then the error word.

## Drill: "No valid host was found"

| Step | Command | Meaning |
| --- | --- | --- |
| Symptom | `openstack server show ID -c status -c fault` | `ERROR`, "No valid host" |
| Capacity | `openstack hypervisor stats show` or per host `hypervisor show` | Free RAM and vCPU below the flavour? |
| Host state | `openstack compute service list` | Compute service disabled or down? |
| Overcommit | Compare allocation ratio in Placement | CPU 4:1 on a host with all vCPUs used |
| Filter | Scheduler log with the request ID | Which filter removed which hosts |
| Fix | Free resources, enable the host, add a host or use a smaller flavour | |

Do not raise overcommit ratios to hide the problem: RAM overcommit causes swapping and OOM kills that every VM on that host feels.

## Check questions

**Walk through the creation of a VM.** See the seven steps above. The value of the answer is knowing which service owns each step and what its log would show.

**Difference between 401 and 403?** 401: authentication failed (no valid token). 403: authenticated, but the policy denies the action for that role.

**Cloud API is down. Are the clients' VMs down?** No. The data plane is separate: the VMs keep running on their compute nodes, and so does their storage. Clients cannot create or change resources until the control plane is back. That is why the control plane runs on three nodes with a load balancer.
