The `{{app}}` application in namespace `{{ns}}` stores its records on a local disk of worker node `w-1`, in `/mnt/disks/{{app}}`, through the PersistentVolume `{{app}}-pv` (StorageClass `{{sc}}`) and the claim `{{app}}-data`. The claim is Pending and the pod of Deployment `{{app}}` stays Pending too.

Find out why and repair the storage, so that the pod runs and the Service `{{app}}` serves the records that are already on `w-1`.

- The data in `/mnt/disks/{{app}}` on `w-1` must stay where it is and as it is (you can look at it with `ssh w-1`).
- Keep a **local** PersistentVolume named `{{app}}-pv` for that directory, in class `{{sc}}` with reclaim policy `Retain`; the claim keeps the name `{{app}}-data`.
- Do not change the Deployment or the Service.
