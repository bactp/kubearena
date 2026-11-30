# Must FAIL: maxUnavailable 1 lets the Deployment drop below {{replicas}} available pods during the update.
kubectl -n {{ns}} patch deployment {{app}} -p '{"spec":{"strategy":{"rollingUpdate":{"maxSurge":{{surge}},"maxUnavailable":1}}}}'
kubectl -n {{ns}} annotate deployment {{app}} kubernetes.io/change-cause='{{cause}}' --overwrite
kubectl -n {{ns}} set env deployment/{{app}} RELEASE={{v2}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
