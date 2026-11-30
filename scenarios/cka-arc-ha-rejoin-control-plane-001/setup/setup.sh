#!/usr/bin/env bash
# Takes cp-3 out of the HA control plane. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
K="kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=20s"
E="etcdctl --endpoints https://127.0.0.1:2379 --cacert /etc/kubernetes/pki/etcd/ca.crt --cert /etc/kubernetes/pki/etcd/server.crt --key /etc/kubernetes/pki/etcd/server.key"
# a fresh HA cluster settles for a while after the last control-plane join: wait for 5 good answers in a row
ok=0
for i in $(seq 1 90); do
  if kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1; then ok=$((ok + 1)); else ok=0; fi
  [ "$ok" -ge 5 ] && break; sleep 2
done
[ "$ok" -ge 5 ]
"$N" cp-1 "[ \$($K get nodes -l node-role.kubernetes.io/control-plane --no-headers | grep -c ' Ready') -eq 3 ]"
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=2 -- sleep 3600
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=150s
# remove cp-3: its etcd member first (from cp-1), then the machine itself and its Node object
id=$("$N" cp-1 "$E member list | awk -F', ' '\$3==\"cp-3\"{print \$1}'")
[ -n "$id" ]
"$N" cp-3 "kubeadm reset -f >/dev/null 2>&1 || true"   # removes its own etcd member when it can reach etcd
"$N" cp-1 "$E member list | grep -q '^$id,' && $E member remove $id >/dev/null 2>&1; true"
"$N" cp-3 'for c in $(ctr -n k8s.io containers ls -q); do ctr -n k8s.io tasks kill -s SIGKILL $c >/dev/null 2>&1 || true; ctr -n k8s.io containers rm $c >/dev/null 2>&1 || true; done; rm -rf /etc/cni/net.d/* /var/lib/etcd; true'
"$N" cp-3 "test ! -e /etc/kubernetes/manifests/kube-apiserver.yaml && ! systemctl is-active --quiet kubelet"
"$N" cp-1 "$K delete node cp-3 --wait=true >/dev/null"
# no usable token and no uploaded certificates are left
"$N" cp-1 "for t in \$(kubeadm token list | awk 'NR>1{print \$1}'); do kubeadm token delete \$t >/dev/null; done; $K -n kube-system delete secret kubeadm-certs --ignore-not-found >/dev/null"
"$N" cp-1 "[ \$($E member list | grep -c started) -eq 2 ]"
