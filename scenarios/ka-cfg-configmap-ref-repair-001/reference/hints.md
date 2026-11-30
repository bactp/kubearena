# Hints
1. `kubectl describe pod` shows exactly what the kubelet could not resolve.
2. Compare the key used by the Deployment with what `kubectl get configmap -o yaml` shows. Keys are case sensitive.
3. Patch the `configMapKeyRef` of the `SETTING` entry in the `web` container (key `log_level`) and wait for the rollout.
