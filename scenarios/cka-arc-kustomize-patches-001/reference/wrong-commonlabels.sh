# Must FAIL: commonLabels also writes tier=staging into the Deployment and Service selectors.
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/commonlabels
kubectl -n {{ns}} rollout status deployment/{{app}}-worker-stg --timeout=100s
