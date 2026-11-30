# Must FAIL: the control-plane copy is removed, but the worker pod is created through the API (not a static pod) and the manifest on w-1 stays ignored.
@cp-1 rm -f /etc/kubernetes/manifests/{{name}}.yaml
kubectl -n {{ns}} run {{name}}-w-1 --image=busybox:1.36.1 --overrides='{"spec":{"nodeName":"w-1"}}' -- sleep 3600
kubectl -n {{ns}} wait --for=condition=Ready pod/{{name}}-w-1 --timeout=90s
