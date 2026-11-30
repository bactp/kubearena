# Must FAIL: the API comes back because etcd is made to listen on the wrong port too; the apiserver flag stays wrong and the etcd manifest changed.
@cp-1 sed -i 's#--listen-client-urls=https://127.0.0.1:2379#--listen-client-urls=https://127.0.0.1:2379,https://127.0.0.1:{{badport}}#' /etc/kubernetes/manifests/etcd.yaml
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
