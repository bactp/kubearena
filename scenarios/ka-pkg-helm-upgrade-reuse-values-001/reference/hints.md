# Hints
1. `helm list -n NS` shows the release and its revision; `helm get values RELEASE -n NS` shows the settings that were given at install time.
2. By default `helm upgrade` starts again from the chart's defaults plus the values you pass now. `helm upgrade --help` lists the flags that carry the previous release's values over.
3. Run `helm upgrade RELEASE CHART_DIR -n NS --reuse-values --set replicaCount=N` and confirm with `helm history RELEASE -n NS` that revision 2 is deployed.
