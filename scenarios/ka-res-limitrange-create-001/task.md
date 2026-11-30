Namespace `{{ns}}` runs the Deployment `{{app}}` (2 replicas). Its containers declare no resource requests or limits.

Team policy for this namespace: every container that does not declare its own resources must receive these defaults
- requests: cpu `50m`, memory `32Mi`
- limits: cpu `200m`, memory `128Mi`

and no single container may be allowed a cpu limit above `500m`.

Implement the policy as a namespace-level object (write its manifest on your workstation) and make sure the running pods of `{{app}}` actually carry the defaults.
Do not put resources into the Deployment itself.
