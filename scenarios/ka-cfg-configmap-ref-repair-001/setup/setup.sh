#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/configmap.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
for i in $(seq 1 30); do
  kubectl -n "$KA_P_NS" get pods -o jsonpath='{.items[*].status.containerStatuses[*].state.waiting.reason}' | grep -q CreateContainerConfigError && break
  sleep 2
done
