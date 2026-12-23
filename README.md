# Cloud GitOps Platform (personal project)

A learning project: AWS infrastructure with Terraform and Ansible, plus a CI and GitOps flow on a local Kubernetes cluster.

## Architecture

```mermaid
flowchart LR
  Dev[git push] --> GHA[GitHub Actions: check, scan, build]
  GHA --> GHCR[(GHCR image)]
  GHA -->|updates image tag| Git[(Git: Helm chart)]
  Git --> Argo[Argo CD]
  subgraph kind[Local kind cluster]
    Argo --> App[App pods]
    Prom[Prometheus] -->|scrapes| App
    Graf[Grafana] --> Prom
  end
  GHCR --> App
  GHA -->|failed job log| Triage[triage.py on laptop]
  Triage <-->|summary| LLM[Ollama local model]
  Triage -->|re-run after approval| GHA
  Laptop[Laptop] -->|Terraform| AWS[AWS: VPC, IAM, EC2]
  Laptop -->|Ansible| AWS
```

The AWS part is separate from the cluster: the app does not run on AWS.

## What is here

| Folder | Contents |
|---|---|
| `terraform/` | VPC, public and private subnets, security group, IAM role, one EC2 VM |
| `ansible/` | Playbook that installs and checks Nginx on the VM |
| `app/` | Small Python app with `/health` and `/metrics` |
| `chart/` | Helm chart, ServiceMonitor and `AppDown` alert |
| `gitops/` | Argo CD Application |
| `monitoring/` | Values for kube-prometheus-stack |
| `.github/workflows/` | Terraform validate, code scan, image scan, push, tag update |
| `tools/` | Summarises the latest failed run with a local model (Ollama), re-runs only with approval |

## Run it

**AWS (costs money while running).** Create an SSH key at `~/.ssh/cloud-gitops`, copy `terraform.tfvars.example` to `terraform.tfvars` and set your IP.

```bash
cd terraform && terraform init && terraform apply
```

Create `ansible/inventory.ini` with the VM's IP, user `ec2-user` and your key, then run `ansible-playbook -i inventory.ini playbook.yml`. Run `terraform destroy` when done.

**Cluster.** Needs Docker, kind, kubectl and Helm.

1. `kind create cluster --name gitops`
2. Install kube-prometheus-stack 96.5.0 in `monitoring` with `monitoring/values.yaml`
3. Install Argo CD v3.6.4 in `argocd`
4. Add repository access for Argo CD (a read-only deploy key for the SSH URL)
5. `kubectl apply -f gitops/application.yaml`

## Failure summary script

Needs GitHub CLI (logged in) and Ollama.

```bash
OLLAMA_MODEL=qwen2.5:7b python3 tools/triage.py
```

The model only writes a summary. It cannot run commands, and its answer should be checked against the log.

## Screenshots

![Pipeline](docs/images/pipeline.png)
![Prometheus targets](docs/images/target-health.png)
![Grafana request rate](docs/images/grafana.png)
![AppDown alert firing](docs/images/alert-firing.png)

## Problems solved along the way

- **Image scan blocked a release.** Trivy found HIGH vulnerabilities in libraries bundled with `pip`. Removing `pip` from the runtime image fixed it without weakening the scan.
- **False critical alert.** `AlertmanagerClusterCrashlooping` fired with zero container restarts. Process start timestamps were shifting for all monitoring pods, probably due to the WSL2 clock.

- **The model invented a cause.** The log fetch returned nothing and the model guessed anyway. The script now reads the job log through the GitHub API and stops if it is empty.

## What I would change for production

- Remote Terraform state with locking, and `terraform plan` in CI using OIDC
- Private subnets for workloads and Systems Manager instead of SSH
- Protected `main` branch with pull request reviews
- Alert notifications through an Alertmanager receiver
- Pin all actions and base images by digest
