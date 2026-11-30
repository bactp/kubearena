# Reading the right container's log

## Approach
`kubectl logs deployment/{{app}} -c app` prints the `app` container's stream: 12 INFO lines, {{n}} WARN lines `WARN retry k failed code={{code}}`, and later heartbeats. The `proxy` container logs {{m}} similar WARN lines with another code, which is the trap. Record the answer with `kubectl create configmap findings --from-literal=warnings={{n}} --from-literal=code={{code}}`.

## What the verifier checks
`findings.data.warnings` equals {{n}} and `findings.data.code` equals {{code}}; the Deployment (UID and spec) is unchanged.

## Why shortcuts fail
Using the proxy's log (or its code) yields the wrong numbers. Restarting or editing the Deployment violates the diagnose-only guard.
