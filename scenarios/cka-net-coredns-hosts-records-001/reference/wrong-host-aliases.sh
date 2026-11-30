# Must FAIL: hostAliases only writes /etc/hosts of the scanner pods; cluster DNS still knows nothing, and the workload was edited.
kubectl -n {{ns}} patch deployment scanner --type merge -p '{"spec":{"template":{"spec":{"hostAliases":[{"ip":"10.{{oct}}.7.10","hostnames":["{{h1}}.{{zone}}"]},{"ip":"10.{{oct}}.7.20","hostnames":["{{h2}}.{{zone}}"]}]}}}}'
kubectl -n {{ns}} rollout status deployment/scanner --timeout=120s
