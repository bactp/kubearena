#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/volumes.yaml"
kubectl -n "$KA_P_NS" wait --for=jsonpath='{.status.phase}'=Bound "pvc/$KA_P_APP-data" --timeout=60s
kubectl -n "$KA_P_NS" wait --for=jsonpath='{.status.phase}'=Bound "pvc/$KA_P_APP-cache" --timeout=60s
