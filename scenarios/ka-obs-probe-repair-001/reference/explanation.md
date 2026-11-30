# Readiness probe on a path that does not exist

## Root cause
The readiness probe requests `/ready`, which the application does not serve (it answers 404), so the pods never become Ready and never join the Service endpoints. The liveness probe is correct (TCP {{port}}), so the containers are not restarted.

## Approach
`describe pod` shows `Readiness probe failed: HTTP probe failed with statuscode: 404`. The application answers `/healthz` on port {{port}}. Patch the readiness probe to `httpGet /healthz` on port {{port}} and wait for the rollout.

## What the verifier checks
Two ready endpoints on {{port}}, zero restarts over a 30 s window, HTTP 200 with the app's body, and both probes still present.

## Why shortcuts fail
Deleting the probes trips the guard; guessing another path that the application does not serve leaves the pods unready.
