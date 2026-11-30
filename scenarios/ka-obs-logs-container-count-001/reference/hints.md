# Hints
1. A Pod with several containers has one log stream per container. `kubectl logs` needs `-c <container>` to pick the right one (`kubectl get pod -o jsonpath='{.items[0].spec.containers[*].name}'` lists the names).
2. Read the whole log of the `app` container and count only the lines that start with `WARN`. Do not mix in the `proxy` container: its WARN lines look similar but carry a different code.
3. Create the answer object with `kubectl create configmap findings --from-literal=warnings=<count> --from-literal=code=<code>` in the namespace. Do not edit the Deployment.
