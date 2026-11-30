# Must FAIL: the container patch has no name, so it is applied to both Deployments; the web container gets the limit and env as well.
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/both
kubectl -n {{ns}} rollout status deployment/{{app}}-worker-stg --timeout=100s
