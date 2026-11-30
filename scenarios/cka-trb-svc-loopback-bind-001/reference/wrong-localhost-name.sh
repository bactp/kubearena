# Must FAIL: "localhost" is the loopback interface again (busybox httpd does not even accept the name), so the pod IP still refuses connections.
kubectl -n {{ns}} set env deployment/{{app}} BIND_ADDRESS=localhost
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
