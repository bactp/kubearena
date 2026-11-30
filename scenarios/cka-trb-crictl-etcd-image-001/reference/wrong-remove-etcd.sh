# Must FAIL: the etcd manifest is moved away, which removes etcd altogether.
@cp-1 mv /etc/kubernetes/manifests/etcd.yaml /var/tmp/etcd.yaml.off
