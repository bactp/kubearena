#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail

# Hidden oracle files (reference replay only): the selftest replays `kubectl` one command per line on the runner and
# cannot write files, so the manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/front.yaml" -f "$KA_FIXTURES/api.yaml" -f "$KA_FIXTURES/db.yaml"
for t in front api db; do kubectl -n "$KA_P_NS" rollout status deployment/$t --timeout=150s; done
