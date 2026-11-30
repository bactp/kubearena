# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} logs deployment/{{app}} --tail=3
kubectl -n {{ns}} exec deployment/{{app}} -- ls -ln /etc/creds/
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"add","path":"/spec/template/spec/securityContext/fsGroup","value":{{uid}}}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=90s
