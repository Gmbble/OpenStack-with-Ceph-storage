# Skill 8. Automation and infrastructure as code

**Why it matters.** Twenty servers configured by hand differ from each other. A server built from code can be rebuilt, reviewed and compared.

## How it works

- **Idempotence.** Running the same automation twice gives the same result and the second run changes nothing. Ansible modules (`package`, `service`, `lineinfile`, `template`) describe a *state*. The shell module describes a *command* and is not idempotent unless you add a condition (`creates:`, `when:`).
- **Ansible parts.** Inventory (hosts and groups), playbook (tasks for groups), roles (reusable bundles), variables, handlers (run only when something changed), Vault (encrypted secrets).
- **Check before change.** `--check --diff` shows what would change without changing it.
- **Git.** Everything that describes the environment lives in Git. A change is a commit that someone reviews. A mistake is undone by reverting it.
- **Declarative against imperative.** Declarative tools (Ansible modules, Terraform, Heat, Kubernetes manifests) describe the wanted end state. Scripts describe steps.
- **Bash and Python for glue.** Use `set -euo pipefail`, quote variables, check exit codes, log what happens. Use Python when the script needs data structures or an API, for example calling the OpenStack SDK.
- **Secrets.** Never in Git in plain text. Use Ansible Vault or a secret store (Vault), and keep files with keys outside the repository.

## What is in this repository

| Item | Purpose |
| --- | --- |
| [labs/ansible/site.yml](../labs/ansible/site.yml) | Small playbook that creates a folder and a file under `/tmp/lab-ansible` and touches nothing else |
| [labs/ansible/inventory.ini](../labs/ansible/inventory.ini) | Inventory that targets the local machine |
| [labs/lib.sh](../labs/lib.sh) | Shell helpers used by all lab scripts: reports hold only what was really collected |
| [design/capacity.py](../design/capacity.py) | Python sizing calculator (see [skill 10](10-presale.md)) |

## Commands and how to read the output

Script: [labs/skill-08-automation.sh](../labs/skill-08-automation.sh)

| Command | What it shows | What to look for |
| --- | --- | --- |
| `ansible --version`, `git --version`, `python3 --version` | Tool versions | Present at all |
| `ansible-playbook -i labs/ansible/inventory.ini labs/ansible/site.yml --check --diff` | Dry run | Lines with `changed` are what would be modified |
| `ansible-playbook ... site.yml` (first run) | Applies | `changed=2` or similar |
| `ansible-playbook ... site.yml` (second run) | Same again | **`changed=0`** proves idempotence |
| `ansible-lint`, `bash -n script.sh`, `shellcheck script.sh` | Static checks | Warnings before the script runs |
| `git log --oneline`, `git diff` | History and pending change | Who changed what and why |

## Drill: find the non-idempotent task

Write a task `shell: echo "line" >> /tmp/lab-ansible/f.txt`. The first run adds a line, the second adds it again, and every run shows `changed`. Replace it with `lineinfile: path=... line="line"`, and the second run shows `changed=0`. A play that always reports changes hides real changes from the reader.

Expected result of the three runs: the dry run lists the changes, the first real run makes them, the second reports `changed=0`.

## Check questions

**What is idempotence and why does it matter?** The result of running twice equals running once. It lets you re-run automation to repair drift, and the second run's `changed=0` is the proof that the server matches the code.

**A playbook works on one host and fails on another. First checks?** Compare facts (`ansible HOST -m setup`), operating system version, package and Python versions, SSH user and sudo rights, and whether a variable is defined only for the first host. Run with `-vvv` and `--limit HOST`.

**Where do passwords go?** Not in the playbook or Git. Encrypt with Ansible Vault or pull from a secret store at run time. Rotate any password that was ever committed, because Git history keeps it.
