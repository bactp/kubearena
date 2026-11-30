#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
M=/etc/kubernetes/manifests/etcd.yaml
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap notes --from-literal=ticket="CHG-$KA_P_BADTAG"
"$N" cp-1 "command -v crictl >/dev/null && grep -qE '^ *image: registry.k8s.io/etcd:[0-9.]+-[0-9]+\$' $M"
"$N" cp-1 "sed -i -E 's#^( *image: registry.k8s.io/etcd:)[0-9.]+-[0-9]+\$#\1$KA_P_BADTAG#' $M"
"$N" cp-1 "grep -q 'etcd:$KA_P_BADTAG\$' $M"
down=0
for i in $(seq 1 60); do
  if kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1; then down=0; else down=$((down + 1)); fi
  [ "$down" -ge 4 ] && break
  sleep 5
done
[ "$down" -ge 4 ] || { echo "the API server never went down" >&2; exit 1; }
