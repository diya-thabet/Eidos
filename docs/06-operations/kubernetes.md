---
title: "Kubernetes (local cluster)"
area: operations
tags: [operations]
source: "docs/archive/KUBERNETES.md, not run"
status: live
last_updated: 2026-12-12
---

# Kubernetes (local cluster)

For testing with kind or minikube. **Sign-in is off in these files: never expose this deployment.**

```bash
./k8s/deploy-local.sh kind        # or: minikube
```

By hand:

```bash
kind create cluster --name eidos-dev
docker build -t eidos-api:latest ./backend
kind load docker-image eidos-api:latest --name eidos-dev
kubectl apply -f deploy/kubernetes/namespace.yaml -f deploy/kubernetes/configmap.yaml -f deploy/kubernetes/secrets.yaml
kubectl apply -f deploy/kubernetes/infrastructure.yaml -f deploy/kubernetes/api.yaml
kubectl -n eidos get pods -w
```

| Service | Ports | Storage | CPU, memory limit |
|---|---|---|---|
| postgres | 5432 | 2 Gi | 500m, 512Mi |
| eidos-api | 8000, NodePort 30080 | 5 Gi for clones | 1000m, 1Gi |
| eidos-worker | none | the API's volume | 1000m, 1Gi |

The worker shares the API's `ReadWriteOnce` volume, so on a cluster with several nodes both must run on the
same one.

kind: `curl http://localhost:30080/health`. minikube:
`minikube -p eidos-dev service eidos-api-nodeport -n eidos --url`.

Remove with `kind delete cluster --name eidos-dev` or `minikube delete -p eidos-dev`. A pending pod usually
means a volume claim; "image not found" means the image was not loaded into the cluster.

## Database

An init container runs `alembic upgrade head` before the API starts.
