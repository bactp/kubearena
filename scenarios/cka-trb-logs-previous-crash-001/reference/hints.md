# Hints
1. `kubectl get pods` shows a restart. The log of the container that runs now (`kubectl logs`) only says that an earlier start failed.
2. The output of the container instance that ended is kept by the kubelet: `kubectl logs <pod> --previous` (or `-p`). Its last line names the rejected value and the range that is accepted.
3. Update `MAX_BATCH` in the ConfigMap. Environment variables are read when a container starts, and the safe-mode marker lives in the pod's emptyDir, so replace the pod (`kubectl rollout restart deployment/{{app}}`).
