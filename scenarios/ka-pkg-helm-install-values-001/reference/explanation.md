# Local chart installed with value overrides

## Approach
`helm show values` reveals `replicaCount`, `service.port` and `greeting`. One `helm install {{rel}} ~/charts/pulse -n {{ns}} --set replicaCount=... --set service.port=... --set-string greeting=...` creates release revision 1 with the objects named `{{rel}}-pulse`.

## What the verifier checks
The release Secret of type `helm.sh/release.v1` (labels `owner=helm`, `name={{rel}}`, `status=deployed`), the Helm ownership annotation on the Deployment, replicas, first env value, Service port, the unchanged default image, rollout and ready endpoints; and that the chart's `values.yaml` and Deployment template are byte-identical to the start.

## Why shortcuts fail
`helm template | kubectl apply` creates the same objects without any release record. Installing with defaults leaves the requested values unset. Editing the chart's defaults produces a correct application but violates the rule to pass values.
