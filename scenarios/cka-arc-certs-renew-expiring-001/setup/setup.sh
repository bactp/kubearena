#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*. Shortens three certificates on cp-1 with kubeadm's own renewal (10 day validity).
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap notes --from-literal=window="$KA_P_DAYS"
"$N" cp-1 'bash -s' <<'EOF'
set -euo pipefail
P=/etc/kubernetes/pki
for f in apiserver apiserver-kubelet-client front-proxy-client etcd/server; do
  openssl x509 -in $P/$f.crt -noout -checkend 25920000 | grep -q 'will not expire'   # all are long-lived in the golden image
done
c=$(mktemp)
printf 'apiVersion: kubeadm.k8s.io/v1beta4\nkind: ClusterConfiguration\nkubernetesVersion: %s\ncertificateValidityPeriod: 240h0m0s\n' "$(kubeadm version -o short)" > "$c"
for x in apiserver apiserver-kubelet-client front-proxy-client; do kubeadm certs renew $x --config "$c" >&2; done
rm -f "$c"
# the API server must serve the short-lived certificate
crictl rm -f $(crictl ps --name kube-apiserver -q) >/dev/null
for i in $(seq 1 60); do
  st=$(openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -checkend 1036800 || true)
  if [[ "$st" == *"will expire"* ]]; then
    kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1 && exit 0
  fi
  sleep 3
done
echo "the API server does not serve the short-lived certificate" >&2
kubeadm certs check-expiration 2>&1 | grep -E '^apiserver |kubelet-client|front-proxy-client' >&2
openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -enddate >&2
exit 1
EOF
