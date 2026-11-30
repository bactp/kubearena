#!/usr/bin/env bash
# Takes w-1 out of the cluster and applies a "hardened base image" that blocks what Kubernetes needs.
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'rc=$?; d=$("$N" w-1 "containerd --version | cut -c1-60; grep -n disabled_plugins /etc/containerd/config.toml; ls /etc/modprobe.d/ | tr \"\\n\" \" \"" 2>&1 | tr "\n" " " | cut -c1-400); echo "SETUP FAILED line $LINENO rc=$rc cmd=[${BASH_COMMAND:0:60}] diag: $d" >&2' ERR
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=1 -- sleep 3600
kubectl -n "$KA_P_NS" patch deployment "$KA_P_APP" --type merge -p '{"spec":{"template":{"spec":{"nodeSelector":{"kubernetes.io/hostname":"w-1"}}}}}'
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=150s
# the worker leaves the cluster
"$N" w-1 "kubeadm reset -f >/dev/null 2>&1 || true"
"$N" w-1 'for c in $(ctr -n k8s.io containers ls -q); do ctr -n k8s.io tasks kill -s SIGKILL $c >/dev/null 2>&1 || true; ctr -n k8s.io containers rm $c >/dev/null 2>&1 || true; done; rm -rf /etc/cni/net.d/*; true'
"$N" w-1 "test ! -e /etc/kubernetes/kubelet.conf && ! systemctl is-active --quiet kubelet"
kubectl delete node w-1 --wait=true
"$N" cp-1 "for t in \$(kubeadm token list | awk 'NR>1{print \$1}'); do kubeadm token delete \$t; done; true"
"$N" cp-1 "[ \$(kubeadm token list | grep -c '^[a-z0-9]\\{6\\}\\.') -eq 0 ]"
# the hardened image: CRI disabled and containerd not started at boot; the baseline (module blocks, hardening sysctls) does not touch Kubernetes' needs
"$N" w-1 "HARD=$KA_P_HARD bash -s" <<'EOF2'
set -euo pipefail
trap 'echo "INNER STEP FAILED line $LINENO: ${BASH_COMMAND:0:80}" >&2' ERR
C=/etc/containerd/config.toml
grep -q '^disabled_plugins = \[\]$' $C
grep -q '^ *SystemdCgroup = true$' $C
sed -i 's/^disabled_plugins = \[\]$/disabled_plugins = ["io.containerd.grpc.v1.cri"]/' $C
systemctl restart containerd
systemctl disable containerd >/dev/null 2>&1
if crictl --timeout 5s info >/dev/null 2>&1; then echo 'CRI still served' >&2; exit 1; fi
# the networking prerequisites are fine on this image: make sure of it (the node ran as a worker before)
modprobe overlay; modprobe br_netfilter
sysctl -w net.ipv4.ip_forward=1 net.bridge.bridge-nf-call-iptables=1 >/dev/null
cat > /etc/modprobe.d/$HARD.conf <<EOF3
# $HARD: kernel modules that are not needed on this host class
install dccp /bin/false
install rds /bin/false
install tipc /bin/false
install cramfs /bin/false
EOF3
modprobe -c | grep -c '^install \(dccp\|rds\|tipc\|cramfs\) /bin/false$' | grep -qx 4
cat > /etc/sysctl.d/zz-$HARD.conf <<EOF3
# $HARD: network and kernel hardening, applied last
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
kernel.kptr_restrict = 2
EOF3
sysctl --system >/dev/null 2>&1
test "$(sysctl -n net.ipv4.ip_forward)" = 1
if systemctl is-enabled --quiet containerd; then exit 1; fi
EOF2
for i in $(seq 1 60); do
  ph=$(kubectl -n "$KA_P_NS" get pods -o jsonpath='{.items[*].status.phase}')
  [ "$ph" = "Pending" ] && exit 0
  sleep 3
done
echo "the pod did not become Pending alone" >&2; exit 1
