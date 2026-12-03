# Wisecow DevOps Assessment

This repository contains the Wisecow application and DevOps implementation for the AccuKnox DevOps Trainee Practical Assessment. The original application is [nyrahul/wisecow](https://github.com/nyrahul/wisecow).

## Objectives

- Containerize and deploy Wisecow on Kubernetes.
- Expose the application through a Kubernetes Service.
- Build and push the image with GitHub Actions.
- Complete system health monitoring and application health-check scripts.
- Challenge goals: automate remote deployment and secure public traffic with TLS.

## Repository contents

- `wisecow.sh` — original Wisecow application script.
- `app/wisecow.sh` — container runtime version used by the root `Dockerfile`.
- `LICENSE` — Apache-2.0 license.
- `Dockerfile` — non-root container image.
- `k8s/` — Deployment, Service, and TLS Ingress manifests.
- `.github/workflows/ci-cd.yml` — build/push to GHCR and optional remote deployment from `main`.
- `scripts/system_health_monitor.py` — CPU, memory, disk, and process-count monitor.
- `scripts/application_health_checker.py` — HTTP status-based uptime check.

## Build and run locally

```bash
docker build -t wisecow:local .
docker run --rm -p 4499:4499 wisecow:local
```

Open `http://localhost:4499`. The health checker can check this endpoint:

```bash
python3 scripts/application_health_checker.py http://localhost:4499/
```

Run the system monitor (it samples CPU for one second by default):

```bash
python3 scripts/system_health_monitor.py
python3 scripts/system_health_monitor.py --cpu-threshold 70 --log-file /tmp/system-health.log
```

Run the focused health-checker tests:

```bash
python3 -m unittest discover -s scripts/tests -v
```

## Kubernetes and TLS

The manifests expect an NGINX Ingress Controller and cert-manager to already be installed in the cluster. Configure a cert-manager `ClusterIssuer` named `letsencrypt-prod`, then replace `wisecow.example.com` in `k8s/ingress.yaml` with a DNS name pointing to the ingress controller. Apply the resources:

```bash
kubectl apply -k k8s/
kubectl get pods,svc,ingress,certificates -n wisecow
```

The Ingress redirects HTTP to HTTPS and requests a certificate into the `wisecow-tls` Secret. TLS terminates at the ingress; traffic from the ingress to the app Service is internal HTTP.

For private GHCR packages, create an image pull Secret in the `wisecow` namespace and reference it in the Deployment. Alternatively, set the published GHCR package visibility to public.

### Local Kubernetes test with Minikube

Minikube lets you test the Deployment and Service locally without a cloud provider. Install [Docker](https://docs.docker.com/engine/install/), [`kubectl`](https://kubernetes.io/docs/tasks/tools/), and [Minikube](https://minikube.sigs.k8s.io/docs/start/), then make sure Docker is running. The cluster needs at least 2 CPUs and 3 GiB of memory. Start it and load the locally built image:

```bash
minikube start -p wisecow-k8s --driver=docker --cpus=2 --memory=3072
docker build -t ghcr.io/vabhinaykumar/wisecow-app:latest .
minikube -p wisecow-k8s image load ghcr.io/vabhinaykumar/wisecow-app:latest
kubectl --context wisecow-k8s apply -k k8s/
kubectl --context wisecow-k8s -n wisecow rollout status deployment/wisecow
```

In another terminal, forward the Service port and test it:

```bash
kubectl --context wisecow-k8s -n wisecow port-forward service/wisecow 4498:4499
```

Then open `http://localhost:4498` or run `python3 scripts/application_health_checker.py http://localhost:4498/`. This local setup tests the application, Deployment, and Service over HTTP. It does not provide public TLS; that requires an ingress controller, cert-manager, a `letsencrypt-prod` ClusterIssuer, and a public DNS name.

## GitHub Actions CI/CD

The single `ci-cd.yml` workflow runs one job for pull requests, pushes, and manual runs. For pull requests targeting `main` (or manual runs from another branch), it runs the Python tests, checks the shell script, and builds the Docker image without publishing it.

When a commit reaches `main` or the workflow is manually run from `main`, it runs the tests, builds, and pushes the image to GHCR with branch, commit-SHA, and `latest` tags.

### Optional remote deployment from GitHub Actions

Remote deployment is optional:

- **Local Minikube:** Leave `ENABLE_K8S_DEPLOYMENT` unset. Remote deployment stays disabled, and no GitHub secret is needed.
- **Remote cluster:** Set the repository Actions variable `ENABLE_K8S_DEPLOYMENT` to `true` and add a `KUBECONFIG` Actions secret with permission to manage the `wisecow` namespace. The GitHub-hosted runner must be able to reach the cluster API. Configure ingress DNS, cert-manager, and GHCR image-pull access as described above. If the secret is missing or invalid, deployment fails.
