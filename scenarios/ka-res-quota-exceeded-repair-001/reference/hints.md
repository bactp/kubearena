# Hints
1. No pods exist at all, so look at what the ReplicaSet reports: `kubectl describe deployment`, `kubectl get events` or the ReplicaSet's conditions. The message names the quota and the numbers.
2. Put `kubectl describe resourcequota` next to the container's resources. Two different dimensions are exceeded, and all 4 replicas have to fit at the same time, so divide each hard limit by 4.
3. Re-size the container with `kubectl set resources deployment/{{app}} --requests=... --limits=...`. Requests of at most 125m CPU / 128Mi and limits of at most 250m CPU / 256Mi per pod fit; then watch the rollout.
