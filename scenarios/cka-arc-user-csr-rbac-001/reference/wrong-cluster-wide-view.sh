# Must FAIL: a ClusterRoleBinding to view gives read access in every namespace.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-csr.yaml
kubectl certificate approve {{user}}-access
kubectl create clusterrolebinding {{user}}-view --clusterrole=view --user={{user}}
