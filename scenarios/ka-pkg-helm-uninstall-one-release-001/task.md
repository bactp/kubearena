Namespace `{{ns}}` contains two Helm releases of the same chart: `{{old}}` and `{{keep}}`. The release `{{old}}` is no longer needed.

From your workstation (`base`; `helm` and `kubectl` work there) remove release `{{old}}` completely: its Deployment and Service must be gone and Helm must keep no record of it (no stored revisions, not even as "uninstalled" history).

Release `{{keep}}`, with its pods, and the ConfigMap `handover-notes` in the same namespace must not be touched, and the namespace has to stay.
