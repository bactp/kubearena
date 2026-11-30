#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
dbg() { kubectl -n "$KA_P_NS" get pods -o wide >&2; kubectl -n kube-system get pods -o wide >&2;
  ip=$(kubectl -n "$KA_P_NS" get pod -l app="$KA_P_APP-server" -o jsonpath='{.items[0].status.podIP}')
  kubectl -n "$KA_P_NS" exec deploy/"$KA_P_APP-client" -- sh -c "nslookup $KA_P_APP 2>&1 | tail -3; wget -q -T 2 -O - http://$ip:$KA_P_PORT/ 2>&1; echo direct=\$?" >&2 || true; kubectl -n "$KA_P_NS" describe pods 2>&1 | grep -E "^Name:|Warning|Readiness|Unhealthy" | tail -12 >&2; exit 1; }
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP-server" --timeout=120s || dbg
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP-client" --timeout=120s || dbg
"$N" w-1 "grep -q '^net.ipv4.ip_forward = 1\$' /etc/sysctl.d/99-k8s.conf"
"$N" w-1 "sed -i 's/^net.ipv4.ip_forward = 1\$/net.ipv4.ip_forward = 0/' /etc/sysctl.d/99-k8s.conf; sysctl --system >/dev/null"
"$N" w-1 "test \"\$(sysctl -n net.ipv4.ip_forward)\" = 0"
for i in $(seq 1 40); do
  r=$(kubectl -n "$KA_P_NS" get deployment "$KA_P_APP-client" -o jsonpath='{.status.readyReplicas}')
  [ -z "$r" ] || [ "$r" = "0" ] && exit 0
  sleep 5
done
echo "the client stayed Ready with forwarding off" >&2; exit 1
