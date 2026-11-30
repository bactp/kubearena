# Must FAIL: permissions without a certificate: the user cannot authenticate.
kubectl -n {{ns}} create role pod-reader --verb=get,list,watch --resource=pods
kubectl -n {{ns}} create rolebinding {{user}}-pod-reader --role=pod-reader --user={{user}}
