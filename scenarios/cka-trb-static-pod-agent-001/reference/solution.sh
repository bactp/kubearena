# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 journalctl -u kubelet --no-pager -n 20
@w-1 sed -i 's/^  image: busybox:1.36.1$/    image: busybox:1.36.1/' /etc/kubernetes/manifests/{{name}}.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{name}}-w-1 --timeout=150s
