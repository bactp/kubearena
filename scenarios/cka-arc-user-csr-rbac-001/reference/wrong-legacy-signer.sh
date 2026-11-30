# Must FAIL: the legacy-unknown signer is not the client-certificate signer.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-legacy.yaml
kubectl certificate approve {{user}}-access
kubectl -n {{ns}} create role pod-reader --verb=get,list,watch --resource=pods
kubectl -n {{ns}} create rolebinding {{user}}-pod-reader --role=pod-reader --user={{user}}
