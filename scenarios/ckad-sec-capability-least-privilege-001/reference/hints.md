# Hints
1. Why do the pods crash? `kubectl logs` on one of them names the failing system call.
2. Binding a port below 1024 needs one specific Linux capability, even for root.
3. Add only that capability under `securityContext.capabilities.add` and keep `drop: [ALL]` and `allowPrivilegeEscalation: false`.
