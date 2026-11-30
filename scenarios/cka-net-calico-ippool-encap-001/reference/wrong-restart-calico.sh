# Must FAIL: restarting the Calico node agents only re-reads the same pool, which still says "no encapsulation".
kubectl -n kube-system delete pods -l k8s-app=calico-node
kubectl -n kube-system rollout status daemonset/calico-node --timeout=150s
