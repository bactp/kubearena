# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 crictl ps --name etcd
@cp-1 grep -n -A2 hostPath: /etc/kubernetes/manifests/etcd.yaml
@cp-1 ls -l /var/lib/etcd/member {{badpath}}/member
@cp-1 sed -i -E 's#^( *path: ){{badpath}}$#\1/var/lib/etcd#' /etc/kubernetes/manifests/etcd.yaml
@cp-1 sleep 20
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/super-admin.conf --request-timeout=5s -n {{ns}} get configmap {{app}}-notes >/dev/null 2>&1; do sleep 3; done'
@cp-1 crictl stop $(crictl ps --name kube-apiserver -q)
@cp-1 sleep 10
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=5s get nodes >/dev/null 2>&1; do sleep 3; done'
