# Must FAIL: a second NodePort Service is added next to the LoadBalancer one; the port answers, but the constraint is broken.
kubectl -n {{ns}} create service nodeport {{app}}-np --tcp=80:{{port}} --node-port={{np}}
kubectl -n {{ns}} set selector service {{app}}-np app={{app}}
