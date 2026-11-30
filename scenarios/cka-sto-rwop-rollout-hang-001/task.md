Deployment `{{app}}` in namespace `{{ns}}` keeps its journal on the claim `{{app}}-data` and serves it through Service `{{app}}`
(the running release is published at `/release.txt`). An update to release `{{v2}}` was started a while ago and still has not finished.

Find out why, then:
- finish the update, so that the application serves release `{{v2}}` with the journal it already has, and
- change the Deployment so that its future updates cannot hang for the same reason.

Constraints:
- The journal must never be mounted by two pods at the same time: the claim keeps the `ReadWriteOncePod` access mode, and it must not be deleted, re-created or replaced by another claim.
- Do not roll back, and keep 1 replica.
