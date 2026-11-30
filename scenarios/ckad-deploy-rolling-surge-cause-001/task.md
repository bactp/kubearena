Deployment `{{app}}` in namespace `{{ns}}` runs {{replicas}} replicas of release `{{v1}}` behind Service `{{app}}`. The release is set by the
container's environment variable `RELEASE`.

Roll out release `{{v2}}`. The current update strategy takes half of the pods down at once, which customers notice. For this rollout and every
later one, the Deployment must:
- never have fewer than {{replicas}} available pods during an update, and
- never run more than {{surge}} pods above {{replicas}} during an update (set this as an absolute number of pods, not a percentage).

Record the reason `{{cause}}` so that `kubectl rollout history deployment/{{app}}` shows it for the new revision.

Production must see one rollout only: the Deployment must end up at revision 2, fully rolled out.

Do not delete and re-create the Deployment, and keep its replica count, image and command.
