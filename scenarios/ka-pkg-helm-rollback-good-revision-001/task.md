The Helm release `{{rel}}` in namespace `{{ns}}` was upgraded several times today. Since the last upgrades its Deployment never finishes rolling out. Work from your workstation (`base`; `helm` and `kubectl` work there; the chart is in `~/charts/pulse`).

Restore the application to the state of the **latest revision of the release that was healthy**, and do it through Helm, so that the release records it as a new revision. Keep the release's history; do not uninstall it. When you are done, the rollout is complete and both pods are ready.
