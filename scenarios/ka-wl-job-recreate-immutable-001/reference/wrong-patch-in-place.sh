# Must FAIL: the API rejects a patch of the immutable completions field; nothing changes.
kubectl -n {{ns}} patch job {{job}} --type merge -p '{"spec":{"completions":5,"parallelism":5}}'
