#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# The sandbox has no internet and local-path-provisioner's helper pod asks for the untagged image `busybox`
# (= busybox:latest, never pulled): pin it to the preloaded tag and restart the provisioner so that it reads the
# change at once. Skipped where the ConfigMap does not exist (kind has its own provisioner setup).
if kubectl -n local-path-storage get configmap local-path-config >/dev/null 2>&1; then
  kubectl -n local-path-storage get configmap local-path-config -o json \
    | sed 's/image: busybox\\n/image: busybox:1.36.1\\n/' | kubectl replace -f - >/dev/null
  kubectl -n local-path-storage get configmap local-path-config -o jsonpath='{.data.helperPod\.yaml}' | grep -m1 'image:' >&2 || true
  kubectl -n local-path-storage rollout restart deployment/local-path-provisioner >/dev/null
  kubectl -n local-path-storage rollout status deployment/local-path-provisioner --timeout=90s >/dev/null
fi
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/pvcs.yaml"
kubectl apply -f "$KA_FIXTURES/writer.yaml"
kubectl -n "$KA_P_NS" wait --for=condition=Ready pod/writer --timeout=120s
sleep 3
kubectl -n "$KA_P_NS" exec writer -- cat /data/state.txt
kubectl -n "$KA_P_NS" delete pod writer --now
kubectl -n "$KA_P_NS" wait --for=jsonpath='{.status.phase}'=Bound "pvc/$KA_P_APP-data" --timeout=60s
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
sleep 5
