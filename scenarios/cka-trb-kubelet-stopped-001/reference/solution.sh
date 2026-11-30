# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 systemctl status kubelet --no-pager
@w-1 systemctl unmask kubelet
@w-1 systemctl enable --now kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
