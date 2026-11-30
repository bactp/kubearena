#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
# wait until the hardened pods have crashed at least once (httpd cannot bind port 80 without a capability)
for i in $(seq 1 40); do
  kubectl -n "$KA_P_NS" get pods -l "app=$KA_P_APP" -o jsonpath='{.items[*].status.containerStatuses[*].restartCount}' | grep -qE '[1-9]' && break
  sleep 3
done
