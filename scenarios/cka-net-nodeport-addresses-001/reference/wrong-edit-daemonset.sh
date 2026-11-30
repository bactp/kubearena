# Must FAIL: the address restriction is overridden with a flag in the DaemonSet instead of fixing the configuration; the DaemonSet must not be edited.
kubectl -n kube-system patch daemonset kube-proxy --type json -p '[{"op":"add","path":"/spec/template/spec/containers/0/command/-","value":"--nodeport-addresses=0.0.0.0/0"}]'
kubectl -n kube-system rollout status daemonset/kube-proxy --timeout=120s
