# Hints
1. A pod gets its own DNS record `<hostname>.<subdomain>.<namespace>.svc.<domain>` only under certain conditions. `kubectl explain pod.spec.hostname` and `kubectl explain pod.spec.subdomain` describe them.
2. The two fields work together: `subdomain` has to be the name of a headless Service in the same namespace, and `hostname` is the first label. The Service already exists and must not change; the Deployment's pod template must.
3. Patch the `db` pod template: replace `hostname` with `{{host}}` and add `subdomain: {{svc}}`, then wait for the rollout. The old pod is replaced by one with the new name.
