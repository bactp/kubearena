# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 cat /var/lib/kubelet/kubeadm-flags.env
@w-1 sed -i 's/--node-labels=tier=batch/--node-labels=tier=web/' /var/lib/kubelet/kubeadm-flags.env
kubectl label node w-1 tier=web --overwrite
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
