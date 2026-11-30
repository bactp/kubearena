The `{{app}}` Deployment in namespace `{{ns}}` writes a start-up record to `/var/lib/{{app}}/boots.log`, but the
record disappears every time its pod is replaced.

A claim for this exact purpose already exists in the namespace and is bound: `{{app}}-store`. Make the Deployment keep
its records there, and roll it out. The claim holds other data too, so only the `journal` directory of the claim
may be visible to this application at `/var/lib/{{app}}` (use a `subPath: journal`). Name the volume in the Pod template `state`, as it is now.

Constraints:
- Do not modify or delete the claim or its volume.
- Do not change the container image or its command.
