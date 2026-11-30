#!/usr/bin/env bash
# Injects the fault. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
U="$KA_P_UNIT.service"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
for d in "$KA_P_APP" frontend cache; do kubectl -n "$KA_P_NS" rollout status deployment/"$d" --timeout=150s; done
URL="http://10.96.$KA_P_OCT.80/"
reach() { kubectl -n "$KA_P_NS" exec deploy/"$1" -- wget -q -T 2 -O - "$URL" 2>/dev/null | grep -q "$KA_P_APP-ok"; }
dbg() { kubectl -n "$KA_P_NS" get pods -o wide >&2; kubectl -n kube-system get pods -o wide >&2; "$N" w-1 'iptables -t raw -S PREROUTING; ip -d link show vxlan.calico | head -3' >&2 || true; exit 1; }
for i in $(seq 1 30); do reach frontend && reach cache && break; [ "$i" = 30 ] && { echo "cross-node traffic does not work before the fault" >&2; dbg; }; sleep 2; done
"$N" w-1 'test -x /usr/sbin/iptables'
printf '%s\n' '[Unit]' 'Description=Host packet filter baseline' 'After=network-online.target' 'Wants=network-online.target' '' \
  '[Service]' 'Type=oneshot' 'RemainAfterExit=yes' \
  'ExecStart=/usr/sbin/iptables -t raw -I PREROUTING -p udp --dport 4789 -j DROP' \
  'ExecStop=-/usr/sbin/iptables -t raw -D PREROUTING -p udp --dport 4789 -j DROP' '' \
  '[Install]' 'WantedBy=multi-user.target' | "$N" w-1 "tee /etc/systemd/system/$U >/dev/null"
"$N" w-1 "systemctl daemon-reload && systemctl enable --now $U >/dev/null 2>&1 && systemctl is-active -q $U"
for i in $(seq 1 30); do reach frontend || exit 0; sleep 2; done
echo "cross-node traffic still works with the filter in place" >&2; dbg
