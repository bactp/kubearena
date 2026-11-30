# Must FAIL: the class binds volumes at once (Immediate) instead of waiting for a consumer.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-immediate-sc.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=120s
