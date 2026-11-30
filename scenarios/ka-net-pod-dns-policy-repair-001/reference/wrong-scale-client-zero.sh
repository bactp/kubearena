# Must FAIL: with no client pod there is nothing that resolves the Service.
kubectl -n {{ns}} scale deployment client --replicas=0
