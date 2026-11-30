The Helm release `{{rel}}` in namespace `{{ns}}` never came up: `helm list -n {{ns}} --all` reports it as failed and its pods cannot start. The chart is `~/charts/pulse` on your workstation (`base`; `helm` and `kubectl` work there).

Get the release into the `deployed` state and the application running, with {{replicas}} replicas and the chart's `greeting` value set to `{{greeting}}`; the image must be the one the chart ships by default. Keep the release's record: do not uninstall it and do not delete its Secrets. All pods must be ready at the end.
