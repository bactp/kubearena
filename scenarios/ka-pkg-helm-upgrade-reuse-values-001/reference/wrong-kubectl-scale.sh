# Must FAIL: the Deployment is scaled behind Helm's back: no new revision exists and the release's recorded state is unchanged.
kubectl -n {{ns}} scale deployment/{{rel}}-pulse --replicas={{replicas}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=100s
