# Reading the previous container instance

## Approach
The first container instance rejected `MAX_BATCH={{bad}}`, wrote `FATAL MAX_BATCH='{{bad}}' rejected: must be a whole number from 1 to {{max}}` to stderr, left a marker in the pod's emptyDir and exited. The kubelet restarted it, the new instance found the marker and started in safe mode, so the pod is Ready and the current log has no reason in it. `kubectl logs --previous` shows the output of the terminated instance and the accepted range. Setting `MAX_BATCH` to `{{max}}` in the ConfigMap is not enough: the variable is read at container start and the marker survives container restarts, so the pod has to be replaced (`kubectl rollout restart`).

## What the verifier checks
The ConfigMap has `MAX_BATCH={{max}}` (and its other key unchanged), the Service answers `mode=normal max_batch={{max}}`, the rollout is complete and the current pod has no restarts over a short window. Guards: the pod spec, replica count and Service are unchanged.

## Why shortcuts fail
Patching the ConfigMap without replacing the pod leaves it in safe mode. A guessed smaller value starts the app, but not with the largest accepted batch size. Overriding the variable in the Deployment changes the pod spec and leaves the ConfigMap wrong.
