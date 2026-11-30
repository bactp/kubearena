# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
kubectl -n {{ns}} describe pod -l app={{app}}
kubectl get pv {{app}}-pv -o yaml
kubectl get nodes --show-labels
@w-1 ls -l /mnt/disks/{{app}}
kubectl delete pv {{app}}-pv --wait=true
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-volume.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
