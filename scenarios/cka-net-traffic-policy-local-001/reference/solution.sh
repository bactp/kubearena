# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} get pods -o wide
kubectl -n {{ns}} get service {{app}} -o yaml
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"internalTrafficPolicy":"Cluster","externalTrafficPolicy":"Cluster"}}'
@base timeout 60 bash -c 'until curl -s -m 3 http://cp-1:{{np}}/ | grep -q {{app}}-ok; do sleep 2; done'
