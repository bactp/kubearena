# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 crictl pods --name etcd
@cp-1 crictl ps -a --name etcd
@cp-1 crictl images | grep etcd
@cp-1 grep -n 'image:' /etc/kubernetes/manifests/etcd.yaml
@cp-1 sed -i -E "s#^( *image: )registry.k8s.io/etcd:{{badtag}}\$#\1$(crictl images | awk '$1 ~ /etcd$/ {print $1":"$2}' | head -n1)#" /etc/kubernetes/manifests/etcd.yaml
@cp-1 timeout 300 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
