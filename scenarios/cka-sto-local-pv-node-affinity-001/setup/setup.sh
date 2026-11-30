#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
# Hidden oracle files (reference replay only); they never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/
# the application's data lives on w-1 only
"$N" w-1 "mkdir -p /mnt/disks/$KA_P_APP && printf '%s\n' '$KA_P_APP records $KA_P_TOKEN' > /mnt/disks/$KA_P_APP/index.html && chmod 644 /mnt/disks/$KA_P_APP/index.html"
"$N" cp-1 "test ! -e /mnt/disks/$KA_P_APP"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/storage.yaml"
kubectl apply -f "$KA_FIXTURES/app.yaml"
# the claim is not bound and cannot be (the only volume of the class sits on a node that does not exist); the pod is unschedulable
for i in $(seq 1 40); do
  kubectl -n "$KA_P_NS" get events --field-selector reason=FailedScheduling -o name | grep -q . && \
    [ "$(kubectl -n "$KA_P_NS" get pvc "$KA_P_APP-data" -o jsonpath='{.status.phase}')" = Pending ] && exit 0
  sleep 3
done
echo "the pod was not reported unschedulable or the claim is not Pending" >&2; exit 1
