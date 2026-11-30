#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl get storageclass standard -o jsonpath='{.volumeBindingMode}' | grep -qx WaitForFirstConsumer
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
# the pod is placed without the scheduler, so the claim never gets a selected node: it stays Pending
for i in $(seq 1 20); do
  kubectl -n "$KA_P_NS" get pods -l app="$KA_P_APP" -o jsonpath='{.items[*].spec.nodeName}' | grep -q cp-1 && break
  sleep 2
done
sleep 15
[ "$(kubectl -n "$KA_P_NS" get pvc "$KA_P_APP-data" -o jsonpath='{.status.phase}')" = Pending ]
