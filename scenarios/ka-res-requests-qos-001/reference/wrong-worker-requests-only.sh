# Must FAIL: only requests are set (no limits), which is Burstable, not Guaranteed.
kubectl -n {{ns}} set resources deployment/{{app}}-worker --requests=cpu=50m,memory=32Mi
