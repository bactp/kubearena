# Must FAIL: the claim is recreated in the default class; the pod runs on a new, empty volume and the records are not served.
kubectl -n {{ns}} scale deployment {{app}} --replicas=0
kubectl -n {{ns}} wait --for=delete pod -l app={{app}} --timeout=90s
kubectl -n {{ns}} delete pvc {{app}}-data --wait=true
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-dynamic.yaml
kubectl -n {{ns}} scale deployment {{app}} --replicas=1
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
