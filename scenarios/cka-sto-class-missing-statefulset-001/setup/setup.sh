#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# Hidden oracle files (reference replay only): the selftest replays commands one per line on the runner, so the
# manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
# The sandbox has no internet and local-path-provisioner's helper pod asks for the untagged image `busybox`: pin it to the
# preloaded tag and restart the provisioner. Skipped where the ConfigMap does not exist.
if kubectl -n local-path-storage get configmap local-path-config >/dev/null 2>&1; then
  kubectl -n local-path-storage get configmap local-path-config -o json \
    | sed 's/image: busybox\\n/image: busybox:1.36.1\\n/' | kubectl replace -f - >/dev/null
  kubectl -n local-path-storage rollout restart deployment/local-path-provisioner >/dev/null
  kubectl -n local-path-storage rollout status deployment/local-path-provisioner --timeout=90s >/dev/null
fi
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/sts.yaml"
for i in $(seq 1 30); do
  n=$(kubectl -n "$KA_P_NS" get pvc --no-headers 2>/dev/null | wc -l)
  [ "$n" -ge 2 ] && break; sleep 2
done
sleep 3
