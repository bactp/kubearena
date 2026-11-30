# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 tail -n 3 /var/log/pods/kube-system_kube-controller-manager-cp-1_*/kube-controller-manager/*.log
@cp-1 sed -i '/- --controllers=\*,-replicaset$/d' /etc/kubernetes/manifests/kube-controller-manager.yaml
@cp-1 timeout 200 bash -c 'until [ "$(kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s -n kube-system get pod kube-controller-manager-cp-1 -o jsonpath={.status.containerStatuses[0].ready})" = true ]; do sleep 3; done'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
