# Hints
1. `kubectl describe pod` shows the event that stops the pod: it names a runtime handler. `kubectl get runtimeclass` lists the classes and the handler each one maps to.
2. A RuntimeClass is only a name for a handler in the node's container runtime configuration. A class is usable only if its handler exists there. The default handler of the CRI runtime is `runc`.
3. Point the pod template at the RuntimeClass whose handler is `runc` (`standard-rt`) with a JSON patch on `/spec/template/spec/runtimeClassName`; do not remove the field and leave the RuntimeClass objects alone.
