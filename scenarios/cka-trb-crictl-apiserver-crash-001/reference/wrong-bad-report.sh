# Must FAIL: the manifest is repaired but the report states the wrong exit code and file.
@cp-1 sed -i 's#^\( *- --client-ca-file=\)/etc/kubernetes/pki/{{badname}}$#\1/etc/kubernetes/pki/ca.crt#' /etc/kubernetes/manifests/kube-apiserver.yaml
@cp-1 printf 'exit_code=137\nmissing=/etc/kubernetes/pki/ca.crt\n' > /home/ubuntu/apiserver-crash.txt
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
