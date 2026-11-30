# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 journalctl -u containerd --no-pager -n 15
@w-1 sed -i 's/^\( *SystemdCgroup = \)ture$/\1true/' /etc/containerd/config.toml
@w-1 systemctl restart containerd
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
