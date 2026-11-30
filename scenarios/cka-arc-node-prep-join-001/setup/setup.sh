#!/usr/bin/env bash
# Takes w-1 out of the cluster and unprepares it. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2' ERR
# the worker leaves the cluster
"$N" w-1 "kubeadm reset -f >/dev/null 2>&1 || true"
"$N" w-1 'for c in $(ctr -n k8s.io containers ls -q); do ctr -n k8s.io tasks kill -s SIGKILL $c >/dev/null 2>&1 || true; ctr -n k8s.io containers rm $c >/dev/null 2>&1 || true; done; rm -rf /etc/cni/net.d/*; true'
"$N" w-1 "test ! -e /etc/kubernetes/kubelet.conf && ! systemctl is-active --quiet kubelet"
kubectl delete node w-1 --wait=true
# and the machine is unprepared: no modules, no sysctls, swap on, runtime on the cgroupfs driver
"$N" w-1 'bash -xs' <<'EOF'
set -euo pipefail
C=/etc/containerd/config.toml
grep -q '^ *SystemdCgroup = true$' $C
sed -i 's/^\( *SystemdCgroup = \)true$/\1false/' $C
systemctl restart containerd
files=$(grep -rlE '^\s*(br_netfilter|overlay)\s*$' /etc/modules-load.d 2>/dev/null || true)
[ -n "$files" ]
for f in $files; do sed -i -E '/^\s*(br_netfilter|overlay)\s*$/d' "$f"; done
modprobe -r br_netfilter 2>/dev/null || true
files=$(grep -rlE 'ip_forward|bridge-nf-call' /etc/sysctl.d /etc/sysctl.conf 2>/dev/null || true)
[ -n "$files" ]
for f in $files; do sed -i -E '/ip_forward|bridge-nf-call/d' "$f"; done
sysctl -w net.ipv4.ip_forward=0 >/dev/null
if [ -e /proc/sys/net/bridge/bridge-nf-call-iptables ]; then sysctl -w net.bridge.bridge-nf-call-iptables=0 >/dev/null; fi
! swapon --show --noheadings | grep -q .
fallocate -l 256M /swapfile; chmod 600 /swapfile; mkswap /swapfile >/dev/null; swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
test "$(sysctl -n net.ipv4.ip_forward)" = 0
EOF
"$N" w-1 'systemctl is-active --quiet containerd'
