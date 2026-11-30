# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 tail -n 5 /var/log/pods/kube-system_kube-apiserver-cp-1_*/kube-apiserver/*.log
@cp-1 sed -i 's#--etcd-servers=https://127.0.0.1:{{badport}}$#--etcd-servers=https://127.0.0.1:2379#' /etc/kubernetes/manifests/kube-apiserver.yaml
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
kubectl get nodes
