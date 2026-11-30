# Must FAIL: one replica makes every request land on the same pod, but the application must keep 3 replicas.
kubectl -n {{ns}} scale deployment {{app}} --replicas=1
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"type":"NodePort","ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}]}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
