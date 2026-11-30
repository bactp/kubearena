# Repair a broken chart, then install it

## Approach
`helm lint` stops at `templates/service.yaml` (`nil pointer evaluating interface {}.port`: the template reads `.Values.servcie.port` but the key in `values.yaml` is `service`). After correcting the spelling, `helm lint` is clean and `helm install` creates release {{rel}} from the directory with the two overrides.

## What the verifier checks
`helm lint` exits 0 on the workstation; release {{rel}} is deployed with {{replicas}} replicas, the Service on port {{port}} (so the value path drives the template), the ConfigMap rendered from `settings`, the container port, a finished rollout and ready endpoints; chart name and version unchanged, the three templates still exist and the Service/Deployment templates still use the values.

## Why shortcuts fail
Deleting the Service template or hard-coding a port gets past the error but loses the Service or the requested port. Installing without the overrides deploys the chart defaults (1 replica, port 80).
