# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
kubectl -n {{ns}} get pods -o wide
@w-1 iptables-save | grep -n 4789
@w-1 grep -rl 4789 /etc/systemd/system
@w-1 systemctl disable --now {{unit}}.service
@w-1 rm -f /etc/systemd/system/{{unit}}.service && systemctl daemon-reload
@w-1 iptables-save | grep -c -- '--dport 4789' || true
