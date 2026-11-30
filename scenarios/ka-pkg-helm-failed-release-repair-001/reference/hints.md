# Hints
1. `helm list -n NS --all` shows releases in every state; `helm history` and `kubectl -n NS describe pod` tell why this one failed.
2. `helm install` cannot reuse the name of a release that exists, even a failed one. `helm upgrade` works on a release in any state and can set new values.
3. A new `helm upgrade` starts from the chart's defaults plus what you pass now (the bad `image.tag` is not carried over unless you ask for `--reuse-values`). Pass `replicaCount` and `greeting`, wait for the rollout, and look at `helm history`.
