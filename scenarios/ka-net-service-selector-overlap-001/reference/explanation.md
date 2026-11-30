# Overlapping Service selectors

## Root cause
The pods of both Deployments carry `app=storefront`; each also has a `component` label naming its application. Both Services select only `app=storefront`, so each gets the pods of both. Clients see answers from the wrong application, and the endpoint lists have five addresses each.

## Approach
Compare `kubectl get pods --show-labels` with `kubectl get endpoints`, then narrow each Service with the label that distinguishes the applications: `kubectl patch service {{a}} --type merge -p '{"spec":{"selector":{"app":"storefront","component":"{{a}}"}}}'` and the same for `{{b}}`. The pod labels are fixed (the Deployments are guarded), so the selector is the only place to fix it.

## What the verifier checks
Service `{{a}}` has three ready endpoints, every one an `{{a}}` pod; Service `{{b}}` has two, all `{{b}}` pods; both Services keep their UID and ports; both Deployments are unchanged.

## Why shortcuts fail
Narrowing only one Service leaves the other mis-routing. Scaling the other application down removes its endpoints. Re-creating the Services (for instance with `kubectl expose`) changes their UID.
