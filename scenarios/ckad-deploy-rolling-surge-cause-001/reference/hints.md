# Hints
1. `kubectl get deployment {{app}} -o yaml`: look at `spec.strategy.rollingUpdate`. Which field bounds the pods that may be unavailable, and which bounds the extra pods?
2. Changing the strategy does not create a revision; changing the pod template does. Change the strategy first, then the release, once.
3. `kubectl rollout history` shows the `kubernetes.io/change-cause` annotation. Annotate the Deployment (the controller copies it to the ReplicaSet of the current revision).
