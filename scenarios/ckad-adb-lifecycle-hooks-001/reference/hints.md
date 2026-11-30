# Hints
1. `kubectl explain deployment.spec.template.spec.containers.lifecycle` and `kubectl explain ...env.valueFrom.fieldRef` show the fields. Export the Deployment (`kubectl -n {{ns}} get deploy {{app}} -o yaml`), edit it and apply it back: same name, so it is an update, not a re-create.
2. httpd already serves `/srv/www` (an `emptyDir` is mounted there) and only needs a page. A hook's `exec` does not run a shell by itself; use `["sh", "-c", "..."]` so that `$BANNER` and `$POD_NAME` are expanded.
3. `POD_NAME` comes from `valueFrom.fieldRef.fieldPath: metadata.name`. The stop side is a `preStop` hook (`sleep {{drain}}`, as `exec` or as the `sleep` action) plus `terminationGracePeriodSeconds: {{grace}}` on the pod spec.
