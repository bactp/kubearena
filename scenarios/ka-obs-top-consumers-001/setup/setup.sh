#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
# Needs golden image v5 (metrics-server manifest in /opt/addons, image preloaded).
set -euo pipefail
N="$KA_NODE_EXEC"
K="kubectl --kubeconfig /etc/kubernetes/admin.conf"
"$N" cp-1 "test -s /opt/addons/metrics-server.yaml"
"$N" cp-1 "$K apply --server-side -f /opt/addons/metrics-server.yaml >/dev/null"
kubectl create namespace "$KA_P_NS"
# the busy pod and the memory pod recognise themselves by a hash of their hostname
h() { printf '%s\n' "$1" | md5sum | cut -c1-12; }
kubectl -n "$KA_P_NS" create configmap "$KA_P_PRE-job" --from-literal=a="$(h "$KA_P_PRE-$KA_P_CPU")" --from-literal=b="$(h "$KA_P_PRE-$KA_P_MEM")"
kubectl apply -f "$KA_FIXTURES/workers.yaml"
kubectl -n kube-system rollout status deployment/metrics-server --timeout=150s
kubectl -n "$KA_P_NS" rollout status statefulset/"$KA_P_PRE" --timeout=120s
kubectl -n "$KA_P_NS" wait --for=condition=Ready pod/"$KA_P_PRE-$KA_P_DECOY" --timeout=60s
# wait until the metrics API reports the busy pod (>=150m) and the memory pod (>=120Mi) clearly on top
for i in $(seq 1 60); do
  top=$(kubectl -n "$KA_P_NS" top pods --no-headers 2>/dev/null || true)
  c=$(echo "$top" | awk -v p="$KA_P_PRE-$KA_P_CPU" '$1==p {sub("m","",$2); print $2+0}')
  m=$(echo "$top" | awk -v p="$KA_P_PRE-$KA_P_MEM" '$1==p {sub("Mi","",$3); print $3+0}')
  if [ "${c:-0}" -ge 150 ] && [ "${m:-0}" -ge 120 ] && [ "$(echo "$top" | wc -l)" -ge 7 ]; then exit 0; fi
  sleep 4
done
echo "metrics never showed the expected usage: $top" >&2; exit 1
