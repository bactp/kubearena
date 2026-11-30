# Must FAIL: the release goes out first with the old strategy, then a restart "applies" the new strategy: revision 3, two rollouts.
kubectl -n {{ns}} set env deployment/{{app}} RELEASE={{v2}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
kubectl -n {{ns}} patch deployment {{app}} -p '{"spec":{"strategy":{"rollingUpdate":{"maxSurge":{{surge}},"maxUnavailable":0}}}}'
kubectl -n {{ns}} annotate deployment {{app}} kubernetes.io/change-cause='{{cause}}' --overwrite
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
