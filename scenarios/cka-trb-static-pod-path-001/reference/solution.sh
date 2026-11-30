# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
kubectl -n {{ns}} get pods -o wide
@w-1 grep staticPodPath /var/lib/kubelet/config.yaml
@w-1 mv /etc/kubernetes/manifests/{{name}}.yaml /etc/kubernetes/{{dir}}/{{name}}.yaml
@cp-1 rm -f /etc/kubernetes/manifests/{{name}}.yaml
@cp-1 timeout 150 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf -n {{ns}} get pod {{name}}-w-1 -o jsonpath="{.status.conditions[?(@.type==\"Ready\")].status}" 2>/dev/null | grep -q True; do sleep 3; done'
kubectl -n {{ns}} get pods -o wide
