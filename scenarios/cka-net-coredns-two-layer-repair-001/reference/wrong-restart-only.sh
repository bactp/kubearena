# Must FAIL: restarting CoreDNS without changing the Corefile keeps serving cluster.lcl, so lookups still return NXDOMAIN.
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
