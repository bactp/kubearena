# Environment and lifecycle hooks

## Approach
The existing Deployment is updated in place (apply or edit). It already runs `httpd` (`command`/`args`) on an `emptyDir` mounted at `/srv/www`; the container gets the variable `BANNER={{banner}}` and `POD_NAME` from the Downward API (`fieldRef: metadata.name`). A `postStart` exec hook runs `sh -c 'echo "$BANNER served by $POD_NAME" > /srv/www/index.html'`. Because the kubelet starts the hook right after the container, httpd already serves the directory and the page appears as soon as the hook has run. A `preStop` hook sleeps {{drain}} seconds and `terminationGracePeriodSeconds: {{grace}}` leaves room for it (the grace period includes the preStop time).

## What the verifier checks
Behaviour: the rollout completes and five requests through the Service return exactly `{{banner}} served by <a pod of the Deployment>`, which only happens when the hook ran inside each pod with both variables. Configuration: `BANNER` and the Downward API `POD_NAME`; the postStart hook references both variables; the preStop hook sleeps {{drain}}; the grace period is {{grace}}. Guards: same Deployment UID and selector, 2 replicas, Service unchanged.

## Why shortcuts fail
Rewriting the main command to write the page serves the right text but has no postStart hook. A hook with hard-coded text and `$(hostname)` serves the right text but ignores the required environment. Forgetting the grace period leaves the pod with the default 30 s, which the task does not accept. The preStop effect itself cannot be observed by a read-only verifier (it only runs on termination), so it is checked by configuration.
