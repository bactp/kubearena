# Per-pod DNS records through a headless Service

## Root cause
A headless Service gives each selected pod an address record, but a pod gets its own named record (`<hostname>.<subdomain>.<ns>.svc.cluster.local`) only when `spec.subdomain` equals the Service's name and `spec.hostname` is set. The `db` template has `hostname: db-0` and no subdomain, so no such name exists, and the hostname is not the required one either.

## Approach
Patch the Deployment's pod template: `hostname: {{host}}`, `subdomain: {{svc}}`. The rolled-out pod publishes `{{host}}.{{svc}}.{{ns}}.svc.cluster.local`; the web server's `/hostname` endpoint shows the pod's hostname, which proves it is the right pod.

## What the verifier checks
From a client pod: the FQDN resolves and `GET /hostname` answers 200 with body `{{host}}`; the Service and the containers of both Deployments are unchanged.

## Why shortcuts fail
Setting only the subdomain publishes the old hostname (`db-0`); setting only the hostname publishes no record at all.
