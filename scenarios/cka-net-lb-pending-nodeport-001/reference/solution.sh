# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} get service {{app}}-lb -o yaml
kubectl -n {{ns}} patch service {{app}}-lb --type merge -p '{"spec":{"allocateLoadBalancerNodePorts":true,"ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}]}}'
@base timeout 60 bash -c 'until curl -s -m 3 http://cp-1:{{np}}/ | grep -q edge-ok; do sleep 2; done'
