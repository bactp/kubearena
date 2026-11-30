#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl apply -f "$KA_FIXTURES/crd.yaml"
kubectl wait --for=condition=Established "crd/beacons.${KA_P_GRP}.kubearena.example" --timeout=60s
kubectl create namespace "$KA_P_NS"
kubectl create namespace "${KA_P_NS}-b"
for n in "$KA_P_NS" "${KA_P_NS}-b"; do
  kubectl -n "$n" create serviceaccount viewer
  kubectl -n "$n" create rolebinding viewers --clusterrole=view --serviceaccount="$n:viewer"
done
kubectl apply -f "$KA_FIXTURES/beacons.yaml"
