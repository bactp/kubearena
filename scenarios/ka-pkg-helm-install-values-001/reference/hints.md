# Hints
1. `helm show values CHART` prints the settings a chart understands (and their defaults); `helm install --help` lists the ways to override them.
2. `--set key=value` overrides a value, nested keys use dots (`service.port`). `--set-string` keeps a value a string.
3. Install with `helm install RELEASE CHART_DIR -n NAMESPACE ...`; check the result with `helm list -n NAMESPACE` and `kubectl -n NAMESPACE get deploy,svc,pods`.
