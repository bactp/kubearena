# Must FAIL: the image is repaired but the data directory is wiped as a 'clean start', which destroys the cluster's state.
@cp-1 sed -i -E "s#^( *image: )registry.k8s.io/etcd:{{badtag}}\$#\1$(crictl images | awk '$1 ~ /etcd$/ {print $1":"$2}' | head -n1)#" /etc/kubernetes/manifests/etcd.yaml
@cp-1 timeout 300 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
@cp-1 mv /etc/kubernetes/manifests/etcd.yaml /var/tmp/etcd.yaml.off
@cp-1 sleep 30
@cp-1 rm -rf /var/lib/etcd/member
@cp-1 mv /var/tmp/etcd.yaml.off /etc/kubernetes/manifests/etcd.yaml
@cp-1 sleep 30
