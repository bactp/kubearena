Namespace `{{ns}}` runs a three-tier application: `front`, `api` and `db`. Each tier is a Deployment with pods labelled `tier=<name>`,
exposed by a Service of the same name on port 80 (the containers listen on {{port}}). Right now there are no NetworkPolicies and every pod can reach every other pod.

Write NetworkPolicy manifests on your workstation and apply them so that, for incoming traffic inside `{{ns}}`:
- `api` accepts connections only from `front`, and `db` accepts connections only from `api`;
- `front` accepts connections from no other tier;
- all other tier-to-tier connections (front to db, api to front, db to api, db to front) are blocked.

Only restrict incoming traffic. Do not modify the Deployments or Services.
