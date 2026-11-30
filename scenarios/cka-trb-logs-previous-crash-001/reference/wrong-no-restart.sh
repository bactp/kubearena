# Must FAIL: the setting is corrected, but the running pod keeps its environment and stays in safe mode.
kubectl -n {{ns}} patch configmap {{app}}-settings -p '{"data":{"MAX_BATCH":"{{max}}"}}'
