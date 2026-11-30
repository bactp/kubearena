On your workstation, `~/kustomize/base` holds a Kustomize base: a Deployment `{{app}}` (image `busybox:1.36`, reads all its environment variables from the ConfigMap `{{app}}-settings`), a Service `{{app}}`, and a `configMapGenerator` that generates `{{app}}-settings` with the literal `LOG_LEVEL=debug`. Do not change these files and do not apply the base itself.

Create the overlay `~/kustomize/overlays/prod` (a `kustomization.yaml` built on the base) so that it
- places everything in namespace `{{ns}}` and prefixes every name with `prod-`;
- adds the label `env=prod` to all objects, including pod templates and selectors;
- runs 3 replicas;
- uses image tag `1.36.1` instead of `1.36` (the old tag is not available here);
- changes the generated ConfigMap so that `LOG_LEVEL=warn`.

Deploy the overlay with `kubectl apply -k`.
