# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 kubeadm join phase preflight --help | head -n 2
@w-1 sed -i 's/^disabled_plugins = \["io.containerd.grpc.v1.cri"\]$/disabled_plugins = []/' /etc/containerd/config.toml
@w-1 systemctl enable containerd && systemctl restart containerd
@cp-1 kubeadm token create abcdef.0123456789abcdef --ttl 1h
@w-1 H=$(curl -sk https://cp-1:6443/api/v1/namespaces/kube-public/configmaps/cluster-info | jq -r .data.kubeconfig | grep certificate-authority-data | awk '{print $2}' | base64 -d | openssl x509 -pubkey -noout | openssl rsa -pubin -outform der 2>/dev/null | openssl dgst -sha256 -hex | awk '{print $NF}'); kubeadm join cp-1:6443 --token abcdef.0123456789abcdef --discovery-token-ca-cert-hash sha256:$H --node-name w-1
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=20s get node w-1 --no-headers | grep -q " Ready"; do sleep 3; done'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
