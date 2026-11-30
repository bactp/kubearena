Your workstation (`base`) holds a Helm chart named `pulse` in the directory `~/charts/pulse`. `helm` and `kubectl` there already talk to the cluster.

Install the chart as a Helm release named `{{rel}}` into the existing namespace `{{ns}}`, with these settings:

- {{replicas}} replicas,
- the Service listens on port {{port}},
- the chart's `greeting` value is `{{greeting}}`.

Everything else keeps the chart's defaults. Pass the settings as values; do not edit the chart's files. The application must be a real Helm release, so that it shows up in `helm list -n {{ns}}`, and all its pods must be ready.
