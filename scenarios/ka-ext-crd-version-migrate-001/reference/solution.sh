# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl get crd tickets.{{grp}}.kubearena.example -o yaml
kubectl patch crd tickets.{{grp}}.kubearena.example --type json -p '[{"op":"replace","path":"/spec/versions/0/served","value":false},{"op":"replace","path":"/spec/versions/0/storage","value":false},{"op":"replace","path":"/spec/versions/1/storage","value":true}]'
kubectl -n {{ns}} get tickets.{{grp}}.kubearena.example
