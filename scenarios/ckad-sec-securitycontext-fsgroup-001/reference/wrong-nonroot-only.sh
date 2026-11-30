# Must FAIL: runAsNonRoot without a user id: the image would run as root, so the container is refused and the rollout never completes.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-nonroot-only.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=60s
