# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 journalctl -u kubelet --no-pager -n 15
@w-1 swapoff -a
@w-1 sed -i '/\sswap\s/d' /etc/fstab
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
