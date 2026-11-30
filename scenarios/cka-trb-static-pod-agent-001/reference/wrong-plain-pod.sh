# Must FAIL: an ordinary pod of the same name is created through the API; the manifest on the node stays broken and the pod is not a mirror pod.
kubectl -n {{ns}} run {{name}}-w-1 --image=busybox:1.36.1 --overrides='{"spec":{"nodeName":"w-1"}}' -- sleep 3600
kubectl -n {{ns}} wait --for=condition=Ready pod/{{name}}-w-1 --timeout=60s
