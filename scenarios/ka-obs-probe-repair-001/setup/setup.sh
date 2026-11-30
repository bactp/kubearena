#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/svc.yaml"
kubectl apply -f "$KA_FIXTURES/web.yaml"
for i in $(seq 1 40); do
  [ "$(kubectl -n "$KA_P_NS" get pods -o jsonpath='{.items[*].status.phase}' | wc -w)" -ge 2 ] && \
    ! kubectl -n "$KA_P_NS" get pods -o jsonpath='{.items[*].status.phase}' | grep -qv Running && break
  sleep 3
done
