# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 sysctl net.ipv4.ip_forward
@w-1 grep -rn ip_forward /etc/sysctl.conf /etc/sysctl.d
@w-1 sed -i 's/^net.ipv4.ip_forward = 0$/net.ipv4.ip_forward = 1/' /etc/sysctl.d/99-k8s.conf
@w-1 sysctl --system
kubectl -n {{ns}} rollout status deployment/{{app}}-client --timeout=150s
