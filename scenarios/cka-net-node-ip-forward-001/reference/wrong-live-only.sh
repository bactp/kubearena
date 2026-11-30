# Must FAIL: forwarding is switched on for now; the file keeps 0 and wins at the next boot.
@w-1 sysctl -w net.ipv4.ip_forward=1
kubectl -n {{ns}} rollout status deployment/{{app}}-client --timeout=150s
