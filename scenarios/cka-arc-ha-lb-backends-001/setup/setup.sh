#!/usr/bin/env bash
# Breaks the HA endpoint: cp-2's API server is down for maintenance and the haproxy backend of cp-3 is wrong.
set -euo pipefail
N="$KA_NODE_EXEC"
C=/etc/haproxy/haproxy.cfg
"$N" base "grep -qE '^\s*server cp-1 [0-9.]+:6443 ' $C && grep -qE '^\s*server cp-3 [0-9.]+:6443 ' $C"
for i in $(seq 1 30); do   # the endpoint answers before the fault (all three backends healthy)
  "$N" -u base "kubectl --request-timeout=10s get --raw /readyz" 2>/dev/null | grep -qx ok && break
  [ "$i" = 30 ] && { echo "k8s-api does not answer before the fault" >&2; exit 1; }; sleep 3
done
# maintenance on cp-2: its API server leaves (the static pod disappears with the manifest)
"$N" cp-2 "mkdir -p /root/maintenance && mv /etc/kubernetes/manifests/kube-apiserver.yaml /root/maintenance/"
"$N" cp-2 "timeout 120 bash -c 'while curl -sk --max-time 2 https://127.0.0.1:6443/readyz >/dev/null; do sleep 2; done'"
# the earlier 'migration' left the cp-3 backend on an address nobody has (health checks take it out, cp-1 keeps serving)
"$N" base "sed -i -E 's/^(\s*server cp-3 )[0-9.]+:6443 /\1$KA_P_BADIP:6443 /' $C && haproxy -c -f $C >/dev/null && systemctl restart haproxy"
ok=0
for i in $(seq 1 40); do   # the endpoint settles on cp-1 alone: six answers in a row
  if "$N" -u base "kubectl --request-timeout=5s get --raw /readyz" 2>/dev/null | grep -qx ok; then ok=$((ok+1)); else ok=0; fi
  [ "$ok" = 6 ] && exit 0
  sleep 2
done
echo "k8s-api does not settle on the remaining API server after the fault" >&2; exit 1
