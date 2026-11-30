# Must FAIL: a coredns-custom ConfigMap (a convention of some managed distributions) is created, but the kubeadm CoreDNS never reads it.
kubectl -n kube-system create configmap coredns-custom --from-literal=legacy.override='hosts { 10.{{oct}}.7.10 {{h1}}.{{zone}} 10.{{oct}}.7.20 {{h2}}.{{zone}} fallthrough }'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
