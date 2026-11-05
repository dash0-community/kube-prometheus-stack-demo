<p align="center">
  <a href="https://www.dash0.com/?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset=".github/assets/dash0-logo-dark.svg">
      <img alt="Dash0" src=".github/assets/dash0-logo-light.svg" height="32">
    </picture>
  </a>
</p>

# kube-prometheus-stack on kind

The companion project for Dash0's
[guide to kube-prometheus-stack](https://www.dash0.com/guides/kube-prometheus-stack?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo).
It runs the chart on a local [kind](https://kind.sigs.k8s.io/) cluster next to
a small checkout service, and builds up a values file that keeps its data,
scrapes the service, delivers alerts, and stays quiet about control-plane
components kind doesn't expose.

<!-- demo:start -->

## Branches

| Branch  | What it holds                                                                  |
| ------- | ------------------------------------------------------------------------------ |
| `main`  | The starting point: a kind cluster, the checkout service, and an alert sink     |
| `final` | The finished setup, one commit per step of the guide (`git log main..final`)   |

## Versions

| Component             | Version                        |
| --------------------- | ------------------------------ |
| kube-prometheus-stack | 96.2.0                         |
| Prometheus Operator   | v0.95.2                        |
| Kubernetes (kind)     | v1.37.0, kind v0.33.0          |
| Helm                  | v4.3.3                         |

## Requirements

- Docker, with about 4 GB of memory free
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) v0.33.0
- `kubectl` and Helm 4

## Run it

### Start the cluster and the demo workloads

```bash
kind create cluster --config kind-config.yaml
docker build -t kps-demo/shop:1.0.0 app/
kind load docker-image kps-demo/shop:1.0.0 --name kps-demo
kubectl apply -f k8s/shop.yaml -f k8s/alert-sink.yaml
```

This starts three workloads:

- `shop/checkout`: a Python service that exposes Prometheus metrics on its
  `http` port. About 15% of its requests fail with a 502.
- `shop/loadgen`: sends the checkout service between two and three requests a second.
- `alert-sink/alert-sink`: an Alertmanager webhook receiver that logs every
  notification it gets. Follow it with
  `kubectl -n alert-sink logs -f deploy/alert-sink`.

### Install kube-prometheus-stack

On `main`, install the chart with its defaults:

```bash
helm install kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version 96.2.0 --namespace monitoring --create-namespace --wait
```

On `final`, install it with the values file the guide builds. Create the
Grafana admin Secret first:

```bash
kubectl create namespace monitoring
kubectl -n monitoring create secret generic grafana-admin \
  --from-literal=admin-user=admin --from-literal=admin-password='change-me'
helm upgrade --install kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version 96.2.0 --namespace monitoring -f values.yaml --wait
kubectl apply -f k8s/
```

### Look at the result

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

## Upgrade

Before each major upgrade, read that version's entry in the chart's
[UPGRADE.md](https://github.com/prometheus-community/helm-charts/blob/main/charts/kube-prometheus-stack/UPGRADE.md),
go one major version at a time, and apply the new version's CRDs first:

```bash
./upgrade-crds.sh <version>
helm upgrade kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --version <version> --namespace monitoring -f values.yaml --wait
```

A release first installed with Helm 3 keeps using client-side apply, which
silently drops fields the old CRDs don't know. Add `--server-side=true` to the
`helm upgrade` to switch it to server-side apply.

## Send it to Dash0

The demo runs entirely on your machine and sends nothing over OTLP. To get the
same ServiceMonitors, PodMonitors, and PrometheusRules into
[Dash0](https://www.dash0.com/?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo), install the Dash0 operator with
[Prometheus CRD support](https://www.dash0.com/docs/dash0/monitoring/kubernetes/dash0-operator/metrics-and-scraping?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo)
enabled.

No Dash0 account yet?
[Start a free trial](https://www.dash0.com/sign-up?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo).

## Clean up

```bash
kind delete cluster --name kps-demo
```

<!-- demo:end -->

## About Dash0

[Dash0](https://www.dash0.com/?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo)
is OpenTelemetry-native observability that closes the loop between the code
you ship and how it runs in production. You see logs, metrics and traces
together, find what broke and why, and take the fix back to your code, all
from the same signals.

Find more hands-on guides at
[dash0.com/guides](https://www.dash0.com/guides?utm_source=github&utm_medium=demo-repo&utm_campaign=kube-prometheus-stack-demo).

## License

Apache-2.0. See [LICENSE](LICENSE).
