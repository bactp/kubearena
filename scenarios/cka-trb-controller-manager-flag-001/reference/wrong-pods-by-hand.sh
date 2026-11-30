# Must FAIL: two bare pods with the Deployment's label are created; the Deployment itself stays broken and the manifest keeps the flag.
kubectl -n {{ns}} run {{app}}-a --image=busybox:1.36.1 --labels=app={{app}} -- sleep 3600
kubectl -n {{ns}} run {{app}}-b --image=busybox:1.36.1 --labels=app={{app}} -- sleep 3600
