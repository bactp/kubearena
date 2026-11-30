# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@base for n in cp-1 cp-2 cp-3; do ip=$(awk -v n=$n '$2==n{print $1; exit}' /etc/hosts); sed -i -E "s/^(\s*server $n )[0-9.]+:[0-9]+ /\1$ip:6443 /" /etc/haproxy/haproxy.cfg; done; haproxy -c -f /etc/haproxy/haproxy.cfg >/dev/null && systemctl restart haproxy
@base timeout 120 bash -c 'until sudo -u ubuntu kubectl --request-timeout=5s get --raw /readyz 2>/dev/null | grep -qx ok; do sleep 2; done'
@base printf 'cp-1\ncp-3\n' > /home/ubuntu/{{report}} && chown ubuntu: /home/ubuntu/{{report}}
