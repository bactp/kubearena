#!/usr/bin/env bash
# Run `kubearena selftest-vm` for the given scenario ids on the KubeVirt sandbox, using the CURRENT working tree
# (scenarios/, schemas/, src/ are copied into the long-lived pod `selftest-runner`; no image rebuild needed).
# At most SLOTS runs at a time across everyone on this machine (flock, default 2): the cluster has room for about two sandboxes
# next to the warm pool and user sessions; raise it only when the cluster has free memory.
#   scripts/selftest-vm-one.sh [--workers N] <scenario-id>...
# Needs KUBECONFIG of the management cluster (the KubeArena host cluster) and kubectl on PATH (or in $KA_BIN).
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="${KUBECONFIG:?set KUBECONFIG to the management cluster}" PATH="${KA_BIN:-$HOME/.local/share/kubearena/bin}:$PATH"
POD=selftest-runner; NS=kubearena
SLOT=""
echo "waiting for a sandbox slot..." >&2
while [ -z "$SLOT" ]; do
  for n in $(seq 1 "${SLOTS:-2}"); do
    exec 9>/tmp/kubearena-vm.$n.lock
    if flock -n 9; then SLOT=$n; break; fi
  done
  [ -n "$SLOT" ] || sleep 5
done
W=/work/$SLOT
kubectl -n $NS get pod $POD >/dev/null 2>&1 || kubectl apply -f deploy/k8s/45-selftest-runner.yaml
kubectl -n $NS wait --for=condition=Ready pod/$POD --timeout=120s >/dev/null
kubectl -n $NS exec $POD -- sh -c "rm -rf $W; mkdir -p $W"
for d in scenarios schemas src; do tar -C . -cf - --exclude=__pycache__ $d | kubectl -n $NS exec -i $POD -- tar -C $W -xf -; done
GI="${KA_GOLDEN_IMAGE:-$(kubectl -n $NS get cm kubearena-platform -o jsonpath='{.data.KA_GOLDEN_IMAGE}')}"   # override to test a new image before deploying it
kubectl -n $NS exec $POD -- env KA_GOLDEN_IMAGE="$GI" KA_ROOT=$W PYTHONPATH=$W/src kubearena selftest-vm "$@" --out /tmp/out-$$.json || true
kubectl -n $NS exec $POD -- sh -c "cat /tmp/out-$$.json 2>/dev/null; rm -f /tmp/out-$$.json" | tail -c 4000
