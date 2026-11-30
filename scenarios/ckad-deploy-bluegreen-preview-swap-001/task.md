Application `{{app}}` in namespace `{{ns}}` runs a blue/green setup with two Deployments, `{{app}}-blue` and `{{app}}-green`, and two Services on port 80:
`{{app}}` (production) and `{{app}}-preview` (the slot that is not live).

Today production runs blue and the new release is deployed on green; both Deployments are healthy with 3 ready pods. `{{app}}-preview` currently shows green.

Promote green:
- `{{app}}` must send every request to green, and `{{app}}-preview` must send every request to blue, so the previous release stays reachable for a quick rollback.

Constraints:
- Keep `{{app}}-blue` running with 3 ready replicas and do not change it.
- Do not delete and re-create the Services or the Deployments, and do not change the green Deployment.
