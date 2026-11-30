# Must FAIL: the Secret exists, but spec.tls references a Secret name that does not exist, so Traefik keeps presenting its default certificate.
@base kubectl --kubeconfig /home/ubuntu/.kube/config -n {{ns}} create secret tls {{app}}-tls --cert=/home/ubuntu/certs/{{host}}.crt --key=/home/ubuntu/certs/{{host}}.key
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"add","path":"/spec/tls","value":[{"hosts":["{{host}}"],"secretName":"{{app}}-cert"}]}]'
@base timeout 60 bash -c 'until curl -s -m 3 -H "Host: {{host}}" http://cp-1:30080/x | grep -q {{app}}-; do sleep 2; done'
