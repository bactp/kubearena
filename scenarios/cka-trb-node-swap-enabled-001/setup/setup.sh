#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
"$N" w-1 "! grep -q failSwapOn /var/lib/kubelet/config.yaml && ! swapon --show --noheadings | grep -q ."
"$N" w-1 'bash -s' <<'EOF'
set -e
fallocate -l 256M /swapfile
chmod 600 /swapfile
mkswap /swapfile >/dev/null
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
systemctl restart kubelet || true
EOF

for i in $(seq 1 50); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  [ "$st" != "True" ] && exit 0
  sleep 5
done
echo "w-1 never went NotReady" >&2; exit 1
