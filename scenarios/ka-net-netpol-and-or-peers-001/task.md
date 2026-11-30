The `{{app}}` service in namespace `{{ns}}` (Service port 80) holds sensitive data. Its ingress is controlled by the NetworkPolicy `{{app}}-ingress`.

The security rule is: **only pods labelled `role=api` that run in a namespace labelled `env=prod`** may connect to `{{app}}`. A review found that other pods get through as well.

Correct the policy so that it enforces exactly that rule:
- the `role=api` pods in `{{ns}}-prod` must keep working,
- every other pod (other roles in `{{ns}}-prod`, `role=api` pods in other namespaces, including `{{ns}}` itself) must be blocked.

Keep the policy `{{app}}-ingress` (edit it, do not delete it) and do not change any labels on pods or namespaces.
