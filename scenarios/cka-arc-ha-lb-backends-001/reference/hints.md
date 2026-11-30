# Hints
1. Two API servers are healthy, yet only one is used behind `k8s-api:6443`. Find out what `k8s-api` is (`getent hosts k8s-api` on `base`) and what sits behind it: `systemctl status haproxy`, `/etc/haproxy/haproxy.cfg`.
2. Compare every `server` line of the backend with the real addresses of `cp-1`, `cp-2` and `cp-3` (`/etc/hosts` on `base`). `curl -k https://<ip>:6443/readyz` from `base` tells you which API servers answer.
3. After editing the configuration, check it with `haproxy -c -f /etc/haproxy/haproxy.cfg` and restart the service. Keep `cp-2` in the list: haproxy's health check skips it while it is down and uses it again when it comes back.
