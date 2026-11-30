The `{{app}}` application in namespace `{{ns}}` should store its files on a volume from the cluster's default StorageClass `standard`. Its claim `{{app}}-data` stays Pending, the pod of Deployment `{{app}}` never starts, and the Service `{{app}}` has no endpoints.

Find out why the volume is not provisioned and repair it, so that the claim is Bound to a volume provisioned by `standard` and the application serves its page.

The pod must keep running on node `cp-1` only. Do not create PersistentVolumes or edit the claim by hand, and do not change the container, the volumes of the pod or the Service.
