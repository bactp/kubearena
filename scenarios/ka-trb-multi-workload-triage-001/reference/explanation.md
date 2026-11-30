# One broken Deployment among four

## Fault
`{{d}}` has `nodeSelector: disktype=ssd`, which matches no node: its pods stay `Pending` with `didn't match Pod's node affinity/selector` (visible in `kubectl get pods` and `describe pod`). Fix: remove the selector (labelling nodes is forbidden).
`{{a}}`, `{{b}}` and `{{c}}` are healthy and must not be touched.

## What the verifier checks
Rollout complete and an HTTP 200 response with the right body for `{{d}}`; all four Deployments still at 2 replicas; the specs and UIDs of `{{a}}`, `{{b}}` and `{{c}}` unchanged; no node has a `disktype` label.

## Why shortcuts fail
Scale-to-zero and node relabelling are caught by the guards.
