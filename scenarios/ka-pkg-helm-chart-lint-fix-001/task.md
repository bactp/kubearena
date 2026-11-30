On your workstation (`base`) the Helm chart `ledger` lives in `~/charts/ledger`. It cannot be installed: `helm lint ~/charts/ledger` reports errors. `helm` and `kubectl` there work against the cluster; namespace `{{ns}}` exists.

1. Find out what is wrong with the chart and repair it, so that `helm lint ~/charts/ledger` reports no errors. Keep all three templates (ConfigMap, Service, Deployment); the settings must keep coming from the values, not be written into the templates; do not rename the chart or change its version.
2. Install the repaired chart from that directory as release `{{rel}}` in `{{ns}}` with {{replicas}} replicas and the Service port {{port}}.

All pods have to be ready at the end.
