In namespace `{{ns}}`, the Deployment `db` (one replica) is exposed by the headless Service `{{svc}}`. Other
applications need to reach that single pod under the stable DNS name
`{{host}}.{{svc}}.{{ns}}.svc.cluster.local`, and also see `{{host}}` as its hostname. Today that name does not resolve.

Make the name work. A `client` Deployment in the namespace is available for testing from inside the cluster.

Constraints:
- Do not modify the Service.
- Do not change the images or arguments of the Deployments.
