# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl get ingressclass
kubectl -n {{ns}} get ingress {{app}} -o yaml
@base kubectl --kubeconfig /home/ubuntu/.kube/config -n {{ns}} create secret tls {{app}}-tls --cert=/home/ubuntu/certs/{{host}}.crt --key=/home/ubuntu/certs/{{host}}.key
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"add","path":"/spec/tls","value":[{"hosts":["{{host}}"],"secretName":"{{app}}-tls"}]}]'
@base timeout 60 bash -c 'until curl -s -m 3 --cacert /home/ubuntu/certs/ca.crt --resolve {{host}}:30443:$(getent hosts cp-1 | cut -d" " -f1) https://{{host}}:30443/x | grep -q {{app}}-; do sleep 2; done'
