Deployment `{{app}}-worker` in namespace `{{ns}}` runs, but the platform rules say worker pods must be in the **Guaranteed** QoS class so that they are the last to be evicted when a node is under pressure.

Make the pods of `{{app}}-worker` Guaranteed.

Constraints:
- Keep the Deployment at 2 replicas and keep its image.
- Do not pin pods to nodes (no nodeName, nodeSelector or affinity).
