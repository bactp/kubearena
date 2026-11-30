#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
# Needs golden image v5: Traefik (IngressClass traefik, NodePorts 30080/30443) and the Gateway API CRDs it watches, from /opt/addons.
set -euo pipefail
N="$KA_NODE_EXEC"
K="kubectl --kubeconfig /etc/kubernetes/admin.conf"
H="$KA_P_HOST"
"$N" cp-1 "test -s /opt/addons/gateway-api-crds.yaml && test -s /opt/addons/traefik.yaml"
"$N" cp-1 "$K apply --server-side -f /opt/addons/gateway-api-crds.yaml >/dev/null && $K wait --for=condition=Established crd --all --timeout=90s >/dev/null"
"$N" cp-1 "$K apply --server-side -f /opt/addons/traefik-namespace.yaml >/dev/null && $K apply --server-side -f /opt/addons/traefik.yaml >/dev/null"
# the site certificate, issued by a lab CA, waits on the workstation (the CA key is not kept)
"$N" -u base "set -e; mkdir -p ~/certs && cd ~/certs
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 365 -subj '/CN=KubeArena Lab CA' 2>/dev/null
openssl req -newkey rsa:2048 -nodes -keyout $H.key -out $H.csr -subj '/CN=$H' 2>/dev/null
printf 'subjectAltName=DNS:%s\n' '$H' > san.ext
openssl x509 -req -in $H.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out $H.crt -days 90 -extfile san.ext 2>/dev/null
rm -f $H.csr san.ext ca.key ca.srl; chmod 600 $H.key; ls $H.crt $H.key ca.crt >/dev/null"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl -n traefik rollout status deployment/traefik --timeout=180s
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
# the controller already serves this host over HTTP (the Ingress has no TLS yet)
for i in $(seq 1 30); do
  [ "$("$N" -u base "curl -s -o /dev/null -m 3 -w '%{http_code}' -H 'Host: $H' http://cp-1:30080/")" = 200 ] && exit 0
  sleep 3
done
echo "traefik does not serve the host on cp-1:30080" >&2; exit 1
