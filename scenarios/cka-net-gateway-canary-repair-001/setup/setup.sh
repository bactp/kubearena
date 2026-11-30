#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
# Needs golden image v5: Gateway API CRDs and Traefik (GatewayClass traefik, NodePort 30080) from /opt/addons.
set -euo pipefail
N="$KA_NODE_EXEC"
K="kubectl --kubeconfig /etc/kubernetes/admin.conf"
"$N" cp-1 "test -s /opt/addons/gateway-api-crds.yaml && test -s /opt/addons/traefik.yaml"
"$N" cp-1 "$K apply --server-side -f /opt/addons/gateway-api-crds.yaml >/dev/null && $K wait --for=condition=Established crd --all --timeout=90s >/dev/null"
"$N" cp-1 "$K apply --server-side -f /opt/addons/traefik-namespace.yaml >/dev/null && $K apply --server-side -f /opt/addons/traefik.yaml >/dev/null"
kubectl create namespace "$KA_P_NS"
kubectl create namespace "$KA_P_GWNS"
kubectl create namespace playground
kubectl -n traefik rollout status deployment/traefik --timeout=180s
kubectl wait --for=condition=Accepted gatewayclass/traefik --timeout=120s
kubectl apply -f "$KA_FIXTURES/infra.yaml"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
for d in "$KA_P_APP-stable" "$KA_P_APP-canary"; do kubectl -n "$KA_P_NS" rollout status deployment/"$d" --timeout=120s; done
kubectl -n playground rollout status deployment/demo --timeout=120s
kubectl -n "$KA_P_GWNS" wait --for=condition=Programmed gateway/shared --timeout=120s
# the symptom: Traefik answers, the application host gets 404
for i in $(seq 1 30); do
  [ "$("$N" -u base "curl -s -o /dev/null -m 3 -w '%{http_code}' -H 'Host: $KA_P_APP.$KA_P_DOMAIN' http://cp-1:30080/")" = 404 ] && exit 0
  sleep 3
done
echo "traefik does not answer on cp-1:30080" >&2; exit 1
