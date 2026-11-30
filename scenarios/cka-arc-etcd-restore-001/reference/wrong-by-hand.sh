# Must FAIL: the objects are repaired through the API; no restore, the old data directory stays in use and the later object remains.
kubectl -n {{ns}} patch configmap ledger --type merge -p '{"data":{"state":"good-{{marker}}-{{ns}}"}}'
kubectl -n {{ns}} create configmap audit --from-literal=owner={{marker}}
