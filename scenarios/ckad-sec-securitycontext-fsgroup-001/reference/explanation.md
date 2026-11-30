# Security contexts at pod and container level

## Approach
Pod level: `runAsNonRoot: true`, `runAsUser`, `runAsGroup`, `fsGroup`, `supplementalGroups`, `seccompProfile: {type: RuntimeDefault}`. Container level: `allowPrivilegeEscalation: false`, `capabilities: {drop: [ALL], add: [NET_BIND_SERVICE]}`. The `fsGroup` makes the kubelet give the emptyDir to that group, which the container's output (`datagid`) shows.

## What the verifier checks
The ten settings, the finished rollout, and the container's own output (uid, gid, a group in `id -G`, group owner of `/data`); Deployment UID, image, command and volumes unchanged.

## Why shortcuts fail
Without `fsGroup` the volume group stays default; adding a capability without dropping `ALL` keeps the default set; `runAsNonRoot` alone is refused by the kubelet for a root image, so no pod starts.
