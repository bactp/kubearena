# Must FAIL: pods start because the quota is gone (quota guard).
kubectl -n {{ns}} delete resourcequota compute
