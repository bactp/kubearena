# Must FAIL: only the deployments rule is fixed; the deployments/scale rule still uses the core API group, so scaling stays Forbidden.
kubectl -n {{ns}} patch role {{app}}-deployer --type json -p '[{"op":"replace","path":"/rules/0/apiGroups","value":["apps"]}]'
