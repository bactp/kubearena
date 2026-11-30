# Hints
1. The QoS class of a pod is derived from its containers' requests and limits. `kubectl get pod -o jsonpath='{.items[*].status.qosClass}'` shows the current class.
2. What must be true for every container to land in Guaranteed? Look at the QoS page on kubernetes.io.
3. Every container needs CPU and memory requests that are equal to its limits; `kubectl set resources` can set both.
