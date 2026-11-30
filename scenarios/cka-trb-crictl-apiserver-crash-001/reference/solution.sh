# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 crictl pods --name kube-apiserver
@cp-1 crictl ps -a --name kube-apiserver
@cp-1 crictl logs $(crictl ps -a --name kube-apiserver --state exited -q | head -n1) 2>&1 | tail -n 5
@cp-1 crictl inspect -o json $(crictl ps -a --name kube-apiserver --state exited -q | head -n1) | jq .status
@cp-1 id=$(crictl ps -a --name kube-apiserver --state exited -q | head -n1); code=$(crictl inspect -o json $id | jq -r .status.exitCode); miss=$(crictl logs $id 2>&1 | grep -o '/etc/kubernetes/pki/[^ :"]*' | head -n1); printf 'exit_code=%s\nmissing=%s\n' "$code" "$miss" > /home/ubuntu/apiserver-crash.txt
@cp-1 cat /home/ubuntu/apiserver-crash.txt
@cp-1 sed -i 's#^\( *- --client-ca-file=\)/etc/kubernetes/pki/{{badname}}$#\1/etc/kubernetes/pki/ca.crt#' /etc/kubernetes/manifests/kube-apiserver.yaml
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
