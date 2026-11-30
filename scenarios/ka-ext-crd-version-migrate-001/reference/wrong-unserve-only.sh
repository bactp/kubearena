# Must FAIL: v1alpha1 is switched off while it is still the storage version (and v1 is not stored).
kubectl patch crd tickets.{{grp}}.kubearena.example --type json -p '[{"op":"replace","path":"/spec/versions/0/served","value":false}]'
