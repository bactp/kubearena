# Hints
1. `kubectl get pods -l app={{app}}`: one pod runs the old release, one new pod is Pending. `kubectl describe` the Pending pod and read the scheduler's message.
2. `ReadWriteOncePod` allows exactly one pod to use the claim, even on the same node. How many pods does a RollingUpdate with the default `maxSurge` run during an update of a 1-replica Deployment?
3. Change the update strategy so the old pod is stopped before the new one starts (`Recreate`, or `maxSurge: 0` with `maxUnavailable: 1`). The stuck update then completes by itself.
