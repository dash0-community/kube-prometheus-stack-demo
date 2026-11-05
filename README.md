# kube-prometheus-stack on kind

The companion repository for Dash0's guide to kube-prometheus-stack. It runs
the chart on a local [kind](https://kind.sigs.k8s.io/) cluster next to a small
checkout service, and builds up a values file that keeps its data, scrapes the
service, delivers alerts, and stays quiet about control-plane components kind
doesn't expose.

| Branch  | What it holds                                                                  |
| ------- | ------------------------------------------------------------------------------ |
| `main`  | The starting point: a kind cluster, the checkout service, and an alert sink     |
| `final` | The finished setup, one commit per step of the guide (`git log main..final`)   |

## Versions

| Component             | Version                        |
| --------------------- | ------------------------------ |
| kube-prometheus-stack | 92.18.0                        |
| Prometheus Operator   | v0.94.2                        |
| Kubernetes (kind)     | v1.37.0, kind v0.33.0          |
| Helm                  | v3.22.1                        |

## Requirements

- Docker, with about 4 GB of memory free
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) v0.33.0
- `kubectl` and Helm 3.8 or later

## Start the cluster and the demo workloads

```bash
kind create cluster --config kind-config.yaml
docker build -t kps-demo/shop:1.0.0 app/
kind load docker-image kps-demo/shop:1.0.0 --name kps-demo
kubectl apply -f k8s/shop.yaml -f k8s/alert-sink.yaml
```

This starts three workloads:

- `shop/checkout`: a Python service that exposes Prometheus metrics on its
  `http` port. About 15% of its requests fail with a 502.
- `shop/loadgen`: sends the checkout service about two requests a second.
- `alert-sink/alert-sink`: an Alertmanager webhook receiver that logs every
  notification it gets. Follow it with
  `kubectl -n alert-sink logs -f deploy/alert-sink`.

## Install kube-prometheus-stack

On `main`, install the chart with its defaults:

```bash
helm install kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version 92.18.0 --namespace monitoring --create-namespace --wait
```

On `final`, install it with the values file the guide builds. Create the
Grafana admin Secret first:

```bash
kubectl create namespace monitoring
kubectl -n monitoring create secret generic grafana-admin \
  --from-literal=admin-user=admin --from-literal=admin-password='change-me'
helm upgrade --install kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version 92.18.0 --namespace monitoring -f values.yaml --wait
kubectl apply -f k8s/
```

## Look at the result

```bash
kubectl -n monitoring port-forward svc/prometheus-operated 9090      # Prometheus
kubectl -n monitoring port-forward svc/alertmanager-operated 9093    # Alertmanager
kubectl -n monitoring port-forward svc/kps-grafana 3000:80           # Grafana
```

- Prometheus targets: <http://localhost:9090/targets>
- Alertmanager: <http://localhost:9093>
- Grafana: <http://localhost:3000>, user `admin`. On `main`, read the generated
  password with
  `kubectl -n monitoring get secret kps-grafana -o jsonpath='{.data.admin-password}' | base64 -d`.

## Clean up

```bash
kind delete cluster --name kps-demo
```

## License

Apache License 2.0. See [LICENSE](LICENSE).
