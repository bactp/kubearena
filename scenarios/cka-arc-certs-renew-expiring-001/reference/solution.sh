# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 kubeadm certs check-expiration
@cp-1 kubeadm certs renew apiserver
@cp-1 kubeadm certs renew apiserver-kubelet-client
@cp-1 kubeadm certs renew front-proxy-client
@cp-1 timeout 240 bash -c 'until openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -checkend 25920000 | grep -q "will not" && kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
@cp-1 kubeadm certs check-expiration
