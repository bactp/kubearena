# Must FAIL: a new HPA from `kubectl autoscale` gets target, bounds and metric right, but the object was re-created and has no behavior.
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=100m
kubectl -n {{ns}} delete hpa {{app}}-hpa
kubectl -n {{ns}} autoscale deployment {{app}} --name={{app}}-hpa --min={{min}} --max={{max}} --cpu={{cpu}}%
