# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get deployment {{app}} -o yaml
kubectl explain pod.spec.containers.lifecycle.postStart
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
