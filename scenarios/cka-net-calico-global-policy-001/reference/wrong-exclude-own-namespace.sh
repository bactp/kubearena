# Must FAIL: only the application's own namespace is exempted; {{ns}}-batch still matches the prefix and stays blocked.
kubectl patch globalnetworkpolicies.crd.projectcalico.org isolate-guests --type json -p '[{"op":"replace","path":"/spec/ingress/0/source/namespaceSelector","value":"kubernetes.io/metadata.name starts with '"'"'{{ns}}'"'"' && kubernetes.io/metadata.name != '"'"'{{ns}}'"'"'"}]'
