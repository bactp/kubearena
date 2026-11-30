# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
kubectl -n {{ns}} get pods
kubectl describe node w-1
@w-1 sed -i '/^maxPods:/d' /var/lib/kubelet/config.yaml
@w-1 systemctl restart kubelet
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
