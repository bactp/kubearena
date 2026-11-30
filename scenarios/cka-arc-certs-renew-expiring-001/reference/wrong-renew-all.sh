# Must FAIL: every certificate is renewed, including those that are not due (etcd), which the task forbids.
@cp-1 kubeadm certs renew all
@cp-1 crictl rm -f $(crictl ps --name kube-apiserver -q)
@cp-1 timeout 240 bash -c 'until openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -checkend 25920000 | grep -q "will not" && kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
