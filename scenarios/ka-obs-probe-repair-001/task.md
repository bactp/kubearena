Service `{{app}}` in namespace `{{ns}}` has no ready endpoints: the pods of its Deployment are running but never become Ready.
The application itself works: it answers `GET /healthz` on port {{port}}.

Repair the Deployment so that both replicas are Ready and the Service has two ready endpoints.
The Deployment must keep both a readiness probe and a liveness probe.
