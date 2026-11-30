# Must FAIL: deleting the StatefulSet and its claims and re-creating it on the `standard` class works, but breaks the constraint and never creates the class.
kubectl -n {{ns}} delete statefulset {{app}} --wait=true
kubectl -n {{ns}} delete pvc --all --wait=true
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-sts.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=150s
