#!/usr/bin/env bash
# Apply the CRDs of a kube-prometheus-stack version before `helm upgrade`.
# Helm installs the chart's CRDs but never upgrades them.
#
#   ./upgrade-crds.sh 96.2.0
#   helm upgrade kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
#     --version 96.2.0 -n monitoring -f values.yaml
#
# --server-side: the largest CRDs are too big for client-side apply's
#   last-applied-configuration annotation (262144 bytes).
# --force-conflicts: takes over the fields Helm set when it created the CRDs.
set -euo pipefail

version="${1:?usage: $0 <chart version>}"

helm show crds oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack --version "$version" \
  | kubectl apply --server-side --force-conflicts -f -
