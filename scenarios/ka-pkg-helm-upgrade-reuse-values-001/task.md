The Helm release `{{rel}}` runs in namespace `{{ns}}` and was installed from the chart in `~/charts/pulse` on your workstation (`base`; `helm` and `kubectl` work there). It currently runs a single replica. Traffic grew, so it has to run **{{replicas}} replicas**.

Make the change as a new revision of the release, using the chart on the workstation. Everything else about the release has to stay exactly as it is now, including the settings that were given when it was first installed. Do not uninstall the release and do not edit the chart. All pods must be ready afterwards.
