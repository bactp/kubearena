# Hints
1. `kubectl explain limitrange.spec.limits` lists the fields. Which one is the default limit and which the default request?
2. A LimitRange is applied by an admission step when a Pod is created. What does that mean for pods that are already running?
3. `kubectl rollout restart deployment/NAME` replaces the pods without changing the Deployment's spec.
4. Check the result with `kubectl get pod -o jsonpath` or `kubectl describe pod`: look at the resources of the new pods.
