# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} get service {{app}} -o wide
kubectl -n kube-system get configmap kube-proxy -o yaml
@cp-1 kubectl --kubeconfig /etc/kubernetes/admin.conf -n kube-system get configmap kube-proxy -o yaml | sed '/^\s*nodePortAddresses:$/{N;s/:\n\s*- .*$/: null/}' | kubectl --kubeconfig /etc/kubernetes/admin.conf replace -f -
kubectl -n kube-system rollout restart daemonset/kube-proxy
kubectl -n kube-system rollout status daemonset/kube-proxy --timeout=120s
@base timeout 60 bash -c 'until curl -s -m 3 http://cp-1:{{np}}/ | grep -q {{app}}-ok; do sleep 2; done'
