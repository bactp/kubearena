# Must FAIL: the pod is moved to a fresh ReadWriteOnce claim; the update finishes, but the journal is gone and the pod's volumes changed.
kubectl -n {{ns}} patch deployment {{app}} --type=merge -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-rwo-claim.yaml
kubectl -n {{ns}} patch deployment {{app}} --type=json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0/persistentVolumeClaim/claimName","value":"{{app}}-data2"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
