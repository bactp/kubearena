Deployment `{{app}}` in namespace `{{ns}}` cannot start: it mounts the claim `{{app}}-claim`, which is stuck in `Pending`.

The application team had to replace this claim, but the data they care about is on the existing PersistentVolume
`{{app}}-vol`, which they kept on purpose. Make the new claim bind to that volume so the Deployment can start.

Constraints:
- Do not delete or re-create the volume, and do not change its reclaim policy or its data path.
- Do not delete or re-create the claim.
