# Hints
1. A Service can keep sending one client to the same endpoint. Look at `kubectl explain service.spec.sessionAffinity` and `service.spec.sessionAffinityConfig`.
2. Reaching the application on a fixed port of every node is the job of a Service of type NodePort; the port number goes into `ports[].nodePort`.
3. Patch the existing Service: `type: NodePort`, `nodePort: {{np}}`, `sessionAffinity: ClientIP`, `sessionAffinityConfig.clientIP.timeoutSeconds: {{timeout}}`.
