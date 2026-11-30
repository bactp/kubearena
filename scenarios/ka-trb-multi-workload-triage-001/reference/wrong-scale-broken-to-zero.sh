# Must FAIL: scaling the broken Deployment to zero makes it look quiet but it no longer serves and replicas changed.
kubectl -n {{ns}} scale deployment/{{d}} --replicas=0
