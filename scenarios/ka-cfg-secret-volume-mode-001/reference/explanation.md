# Permission denied on a mounted Secret

## Root cause
The Secret volume is mounted with `defaultMode: 0440` (group read), but the mounted files are owned by `root:root` and the container runs as the non-root user and group `{{uid}}`. Nothing gives that group access to the files: the pod has no `fsGroup`, so the "group read" bit applies to the root group only and the application is denied.

## Approach
`kubectl exec ... -- ls -ln /etc/creds/` shows `root root -r--r-----` while `id` shows uid/gid `{{uid}}`. Set `securityContext.fsGroup` on the pod (for example to the application's group id `{{uid}}`): the mounted files get that group and the container process joins it, so the existing 0440 mode now grants read. The pod is replaced and the log switches to `READ ok`.

## What the verifier checks
The latest log lines are successful reads without denials; `defaultMode` is at most 0440; the pod still runs as the same non-root user; the Secret's data is unchanged and still mounted as a Secret volume.

## Why shortcuts fail
Mode 0444 works but exposes the token to every user of the container (guard). Running as root violates the identity constraint. `supplementalGroups` adds a group to the process but does not change the group of the files, so they stay `root:root` and the read is still denied.
