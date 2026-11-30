# Hints
1. Look at the pod status and at the events of one pod (`kubectl describe pod`). Why is the container not starting?
2. The events name a volume source that is missing. List what really exists in the namespace (`kubectl get configmap`).
3. Point the volume of the Deployment at the existing ConfigMap and wait for the rollout.
