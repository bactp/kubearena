The `Ticket` custom resource (API group `{{grp}}.kubearena.example`) was first published as `v1alpha1`; `v1` has been
available for a while. The `v1alpha1` version is being retired.

Change the CustomResourceDefinition so that `v1` is the storage version (`storage: true`) and stays served,
and `v1alpha1` is no longer served (`served: false`) and no longer the storage version. The five existing Tickets in namespace `{{ns}}` must still be there
afterwards.

Constraints:
- Do not delete and re-create the CRD.
