The Deployment `{{app}}` in namespace `{{ns}}` should run 6 pods on node `w-1` (it is pinned there on purpose). Some of them stay Pending; `kubectl describe` on a Pending pod shows the reason.

Find where the limit comes from and remove it at its source on the node (`ssh w-1`, sudo available), so that all 6 replicas run. Do not scale the Deployment down, do not edit it, and do not change anything else in the kubelet's configuration.
