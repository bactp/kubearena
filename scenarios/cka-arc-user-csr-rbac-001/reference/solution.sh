# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-csr.yaml
kubectl certificate approve {{user}}-access
kubectl -n {{ns}} create role pod-reader --verb=get,list,watch --resource=pods
kubectl -n {{ns}} create rolebinding {{user}}-pod-reader --role=pod-reader --user={{user}}
kubectl wait --for=jsonpath={.status.certificate} csr/{{user}}-access --timeout=60s
