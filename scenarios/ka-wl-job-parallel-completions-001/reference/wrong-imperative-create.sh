# Must FAIL: kubectl create job has no completions/parallelism flags, so the Job runs one pod.
kubectl -n {{ns}} create job {{job}} --image=busybox:1.36.1 -- sh -c "echo shard=0"
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=100s
