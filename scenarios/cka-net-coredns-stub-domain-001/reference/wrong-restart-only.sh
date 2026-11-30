# Must FAIL: restarting CoreDNS reloads the same stale address.
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
