# Packaged chart, values file and an override

## Approach
`helm install {{rel}} ~/charts/pulse-0.3.0.tgz -n {{ns}} -f ~/deploy/{{rel}}-values.yaml --set replicaCount={{replicas}}`. The file supplies greeting, region, port and the resource requests/limits; `--set` overrides the file's 3 replicas.

## What the verifier checks
The deployed release Secret, Helm ownership annotation and chart label `pulse-0.3.0`, greeting, region, Service port, the memory limit and cpu request from the file, the replica count from the override, a finished rollout with ready endpoints, and the values file and package unchanged (sha256).

## Why shortcuts fail
Using the file alone leaves 3 replicas. Typing the visible values loses the nested resources block. Editing the file satisfies the cluster state but breaks the rule that the file stays as it is.
