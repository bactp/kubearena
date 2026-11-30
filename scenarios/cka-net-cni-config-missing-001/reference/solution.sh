# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 journalctl -u kubelet --no-pager -n 10
@w-1 ls -la /etc/cni/net.d /opt/cni/bin
kubectl -n kube-system get pods -o wide -l k8s-app=calico-node
kubectl -n kube-system delete pod -l k8s-app=calico-node --field-selector spec.nodeName=w-1
kubectl -n kube-system rollout status daemonset/calico-node --timeout=150s
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
