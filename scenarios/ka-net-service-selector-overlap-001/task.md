In namespace `{{ns}}`, the Services `{{a}}` and `{{b}}` front two different applications (Deployments of the same
names), but requests sent to one of them are sometimes answered by pods of the other.

Make each Service route only to the pods of its own application.

Constraints:
- Do not delete and re-create the Services; keep their ports.
- Do not change the Deployments (labels, replicas, images).
