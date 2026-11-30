# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl api-resources --api-group={{grp}}.kubearena.example
kubectl get clusterrole view -o yaml
kubectl create clusterrole beacon-view --verb=get,list,watch --resource=beacons.{{grp}}.kubearena.example
kubectl label clusterrole beacon-view rbac.authorization.k8s.io/aggregate-to-view=true
