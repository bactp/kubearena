#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
# the task starts once the first instance has failed and the second one runs (Ready, restartCount 1, safe mode)
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=180s
for i in $(seq 1 60); do
  rc=$(kubectl -n "$KA_P_NS" get pods -l app="$KA_P_APP" -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}')
  [ "$rc" = "1" ] && exit 0
  sleep 2
done
echo "the pod never restarted into safe mode" >&2; exit 1
