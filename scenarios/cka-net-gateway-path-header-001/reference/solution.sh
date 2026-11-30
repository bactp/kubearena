# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl get gatewayclass traefik
kubectl -n {{ns}} get services
@base printf '%s\n' 'apiVersion: gateway.networking.k8s.io/v1' 'kind: Gateway' 'metadata: {name: {{gw}}, namespace: {{ns}}}' 'spec:' '  gatewayClassName: traefik' '  listeners:' '  - {name: web, protocol: HTTP, port: 8000, hostname: {{host}}}' > /tmp/gw.yaml
@base printf '%s\n' 'apiVersion: gateway.networking.k8s.io/v1' 'kind: HTTPRoute' 'metadata: {name: {{app}}-routes, namespace: {{ns}}}' 'spec:' '  parentRefs: [{name: {{gw}}, sectionName: web}]' '  hostnames: [{{host}}]' '  rules:' '  - matches: [{path: {type: PathPrefix, value: /api}}, {headers: [{name: X-Client, value: {{client}}}]}]' '    backendRefs: [{name: {{app}}-api, port: 8080}]' '  - matches: [{path: {type: PathPrefix, value: /}}]' '    backendRefs: [{name: {{app}}-web, port: 80}]' > /tmp/route.yaml
@base kubectl --kubeconfig /home/ubuntu/.kube/config apply -f /tmp/gw.yaml -f /tmp/route.yaml
kubectl -n {{ns}} wait --for=condition=Programmed gateway/{{gw}} --timeout=90s
@base timeout 60 bash -c 'until curl -s -m 3 -H "Host: {{host}}" http://cp-1:30080/api/x | grep -q {{app}}-api; do sleep 2; done'
