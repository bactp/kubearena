Ingress `{{app}}` in namespace `{{ns}}` is meant to publish host `{{app}}.{{ns}}.kubearena.example` (path `/`) to the
Service `{{app}}`, through the IngressClass named `{{class}}`. The cluster has no ingress controller, so you cannot
test it with traffic; make the Ingress object itself correct so that a controller of that class would accept it
and route to the right place.

Constraints:
- Reference the Service's port by its **name**, not by its number.
- Do not delete and re-create the Ingress, and keep its host and path rule.
- Do not modify the Service or the Deployment.
