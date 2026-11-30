# Must FAIL: the API comes back through cp-2, but the maintenance is ended and the load balancer is still wrong.
@cp-2 mv /root/maintenance/kube-apiserver.yaml /etc/kubernetes/manifests/
@cp-2 timeout 180 bash -c 'until curl -sk --max-time 2 https://127.0.0.1:6443/readyz | grep -qx ok; do sleep 3; done'
@base printf 'cp-1\ncp-2\ncp-3\n' > /home/ubuntu/{{report}}
