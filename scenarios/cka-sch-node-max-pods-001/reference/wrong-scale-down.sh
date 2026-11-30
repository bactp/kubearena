# Must FAIL: the Deployment is scaled down until it fits; the node limit stays.
kubectl -n {{ns}} scale deployment {{app}} --replicas=2
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
