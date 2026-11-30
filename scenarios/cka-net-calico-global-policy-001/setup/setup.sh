#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl get crd globalnetworkpolicies.crd.projectcalico.org >/dev/null
for n in "$KA_P_NS" "$KA_P_NS-batch" "$KA_P_NS-guest"; do kubectl create namespace "$n"; done
kubectl apply -f "$KA_FIXTURES/apps.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=150s
kubectl -n "$KA_P_NS" rollout status deployment/frontend --timeout=150s
kubectl -n "$KA_P_NS-batch" rollout status deployment/reports --timeout=150s
kubectl -n "$KA_P_NS-guest" rollout status deployment/visitor --timeout=150s
URL="http://$KA_P_APP.$KA_P_NS.svc.cluster.local/"
reach() { kubectl -n "$1" exec deploy/"$2" -- wget -q -T 2 -O - "$URL" 2>/dev/null | grep -q "$KA_P_APP-ok"; }
dbg() { echo "calico: $(kubectl -n kube-system get ds calico-node -o jsonpath='{.spec.template.spec.containers[0].image}')" >&2
        kubectl get globalnetworkpolicies.crd.projectcalico.org -o name >&2 || true; exit 1; }
for i in $(seq 1 30); do reach "$KA_P_NS" frontend && reach "$KA_P_NS-guest" visitor && break
  [ "$i" = 30 ] && { echo "the application is not reachable before the fault" >&2; dbg; }; sleep 2; done
kubectl apply -f "$KA_FIXTURES/policy.yaml"
# wait until Felix enforces the policy: the frontend and the visitor are both refused
for i in $(seq 1 45); do
  if ! reach "$KA_P_NS" frontend && ! reach "$KA_P_NS-guest" visitor; then exit 0; fi
  sleep 2
done
echo "the global policy is not enforced" >&2; dbg
