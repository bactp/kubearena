#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
# the application itself answers through the Service inside the cluster
for i in $(seq 1 20); do
  kubectl -n ka-probe exec probe -- wget -q -T 2 -O - "http://$KA_P_APP-lb.$KA_P_NS.svc.cluster.local/" 2>/dev/null | grep -q "$KA_P_APP-edge-ok" && break
  [ "$i" = 20 ] && { echo "the Service does not answer in the cluster" >&2; exit 1; }
  sleep 2
done
"$N" -u base 'command -v curl >/dev/null'
test -z "$(kubectl -n "$KA_P_NS" get service "$KA_P_APP-lb" -o jsonpath='{.spec.ports[0].nodePort}')"
