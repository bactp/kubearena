The StatefulSet `{{app}}` in namespace `{{ns}}` has two pods that never start. Find out what they are waiting for and fix it without touching the StatefulSet.

Requirements for what you create:
- The storage must be provisioned dynamically by the same provisioner that the cluster's existing `standard` StorageClass uses.
- Volumes created for these claims must be kept (not deleted) when their claim is deleted.
- A volume must only be created once a pod that uses the claim has been scheduled.
- The new class must not become a default class.

Do not delete or re-create the StatefulSet or its claims, and do not modify the `standard` class.
