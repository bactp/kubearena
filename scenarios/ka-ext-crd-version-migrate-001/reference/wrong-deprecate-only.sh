# Must FAIL: v1alpha1 is only marked deprecated; it is still stored and still served.
kubectl patch crd tickets.{{grp}}.kubearena.example --type json -p '[{"op":"add","path":"/spec/versions/0/deprecated","value":true}]'
