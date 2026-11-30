Deployment `{{app}}` in namespace `{{ns}}` has two replicas and neither is starting: the pods stay in `ContainerCreating`.

The platform policy says every workload must name a **RuntimeClass**; the cluster offers several. Get the Deployment
running while it still names a RuntimeClass, choosing one that this cluster's nodes can actually run.

Constraints:
- Keep a `runtimeClassName` on the pods (do not remove it).
- Do not delete or edit the RuntimeClass objects.
