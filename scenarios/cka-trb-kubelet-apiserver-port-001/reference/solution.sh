# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 systemctl is-active kubelet
@w-1 journalctl -u kubelet --no-pager -n 20
@w-1 grep server: /etc/kubernetes/kubelet.conf
@w-1 sed -i -E 's#^( *server: https://[0-9.]+):{{badport}}$#\1:6443#' /etc/kubernetes/kubelet.conf
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
