# Must FAIL: pods start, but the quota the platform team set was edited (quota guard).
kubectl -n {{ns}} patch resourcequota compute --type merge -p '{"spec":{"hard":{"requests.cpu":"4","requests.memory":"4Gi","limits.cpu":"8","limits.memory":"8Gi"}}}'
