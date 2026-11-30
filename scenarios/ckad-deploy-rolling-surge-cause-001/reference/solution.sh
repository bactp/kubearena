# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get deployment {{app}} -o yaml
kubectl -n {{ns}} patch deployment {{app}} -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":{{surge}},"maxUnavailable":0}}}}'
kubectl -n {{ns}} annotate deployment {{app}} kubernetes.io/change-cause='{{cause}}' --overwrite
kubectl -n {{ns}} set env deployment/{{app}} RELEASE={{v2}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
kubectl -n {{ns}} rollout history deployment/{{app}}
