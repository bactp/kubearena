# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} get service {{app}} -o yaml
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"type":"NodePort","ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}],"sessionAffinity":"ClientIP","sessionAffinityConfig":{"clientIP":{"timeoutSeconds":{{timeout}}}}}}'
@base timeout 60 bash -c 'until curl -s -m 3 http://cp-1:{{np}}/ | grep -q {{app}}-; do sleep 2; done'
