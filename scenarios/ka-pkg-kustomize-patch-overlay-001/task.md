On your workstation (`base`) the directory `~/kustomize/base` contains a Kustomize base: a Deployment and a Service, both named `{{app}}`. The Deployment's image tag is not available in this cluster.

Create the overlay `~/kustomize/overlays/canary` (a `kustomization.yaml` that builds on the base) and deploy it with `kubectl apply -k`. The result in namespace `{{ns}}` (which exists) must be:

- every object carries the label `track: canary`, also in the pod template and in the selectors, so the Service only reaches the canary pods;
- every name gets the suffix `-canary` (`{{app}}-canary`);
- the Deployment runs 2 replicas and uses the image `registry.k8s.io/e2e-test-images/agnhost` with tag `2.53`.

Do not edit the files of the base and do not apply the base itself. All pods must be ready afterwards.
