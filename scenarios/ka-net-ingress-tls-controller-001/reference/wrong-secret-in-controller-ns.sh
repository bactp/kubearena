# Must FAIL: the TLS Secret is created in the controller's namespace; an Ingress can only use Secrets from its own namespace.
@base kubectl --kubeconfig /home/ubuntu/.kube/config -n traefik create secret tls {{app}}-tls --cert=/home/ubuntu/certs/{{host}}.crt --key=/home/ubuntu/certs/{{host}}.key
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"add","path":"/spec/tls","value":[{"hosts":["{{host}}"],"secretName":"{{app}}-tls"}]}]'
@base timeout 60 bash -c 'until curl -s -m 3 -H "Host: {{host}}" http://cp-1:30080/x | grep -q {{app}}-; do sleep 2; done'
