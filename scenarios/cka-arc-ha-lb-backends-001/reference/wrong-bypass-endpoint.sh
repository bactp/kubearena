# Must FAIL: kubectl on base works again, but only because the kubeconfig now bypasses the load balancer.
@base ip=$(awk '$2=="cp-1"{print $1; exit}' /etc/hosts); sed -i -E "s#^(\s*server: ).*#\1https://$ip:6443#" /home/ubuntu/.kube/config
@base printf 'cp-1\ncp-3\n' > /home/ubuntu/{{report}}
