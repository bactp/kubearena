# Must FAIL: cp-3 joins, but as a worker: no etcd member, no API server on it.
@cp-1 kubeadm token create abcdef.0123456789abcdef --ttl 1h
@cp-3 H=$(curl -sk https://k8s-api:6443/api/v1/namespaces/kube-public/configmaps/cluster-info | jq -r .data.kubeconfig | grep certificate-authority-data | awk '{print $2}' | base64 -d | openssl x509 -pubkey -noout | openssl rsa -pubin -outform der 2>/dev/null | openssl dgst -sha256 -hex | awk '{print $NF}'); kubeadm join k8s-api:6443 --token abcdef.0123456789abcdef --discovery-token-ca-cert-hash sha256:$H --node-name cp-3
@cp-1 timeout 300 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=20s get node cp-3 --no-headers | grep -q " Ready"; do sleep 3; done'
