# Must FAIL: the volume is recreated as a hostPath volume without node affinity; the pod happens to land on w-1, but it is no longer a local volume.
kubectl delete pv {{app}}-pv --wait=true
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-hostpath.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
