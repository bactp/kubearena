#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/releases.yaml"
kubectl apply -f "$KA_FIXTURES/services.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP-blue" --timeout=120s
# both releases are healthy; production still selects blue and the preview Service selects green
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP-green" --timeout=120s
