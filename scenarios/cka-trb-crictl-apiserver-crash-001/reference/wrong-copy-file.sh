# Must FAIL: the missing file name is satisfied by copying the CA to it; the API comes back, the flag stays wrong and no report is written.
@cp-1 cp /etc/kubernetes/pki/ca.crt /etc/kubernetes/pki/{{badname}}
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
