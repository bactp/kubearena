# Must FAIL: restarting kube-proxy reloads the same configuration; node ports stay limited to an address range the node is not in.
kubectl -n kube-system rollout restart daemonset/kube-proxy
kubectl -n kube-system rollout status daemonset/kube-proxy --timeout=120s
