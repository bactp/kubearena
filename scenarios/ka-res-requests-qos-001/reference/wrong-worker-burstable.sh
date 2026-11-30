# Must FAIL: worker requests are lower than its limits, which is Burstable, not Guaranteed.
kubectl -n {{ns}} set resources deployment/{{app}}-worker --requests=cpu=25m,memory=16Mi --limits=cpu=50m,memory=32Mi
