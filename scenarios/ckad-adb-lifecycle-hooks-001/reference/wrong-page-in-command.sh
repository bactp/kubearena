# Must FAIL: the page is written by the main command (sh -c '...; exec httpd'), there is no postStart hook.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-command.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
