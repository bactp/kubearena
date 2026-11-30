# Hints
1. `kubectl create serviceaccount` creates the account, but `automountServiceAccountToken` is a field of the ServiceAccount object, so write it as YAML (or `kubectl patch`).
2. A projected volume looks like `volumes: [{name: ..., projected: {sources: [{serviceAccountToken: {audience: ..., expirationSeconds: ..., path: ...}}]}}]`; `kubectl explain pod.spec.volumes.projected.sources.serviceAccountToken` lists the fields. Mount that volume at the requested directory.
3. Set `spec.template.spec.serviceAccountName`. Check with `kubectl logs deployment/<name>` once the rollout is done: the container reports what it can see.
