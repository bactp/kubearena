#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# Hidden oracle files (reference replay only); they never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/legacy-rs.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
for i in $(seq 1 60); do
  [ "$(kubectl -n "$KA_P_NS" get rs "$KA_P_APP-v1" -o jsonpath='{.status.readyReplicas}')" = 2 ] && exit 0
  sleep 2
done
echo "legacy ReplicaSet not ready" >&2; exit 1
