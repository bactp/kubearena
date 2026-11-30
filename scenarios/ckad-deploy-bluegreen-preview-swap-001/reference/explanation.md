# Blue/green promotion with a preview slot

## Approach
Both releases are healthy. A Service sends traffic to the pods its selector matches, so the promotion is two selector edits:
1. Patch the selector of `{{app}}` to `app={{app}}, slot=green`.
2. Patch the selector of `{{app}}-preview` to `app={{app}}, slot=blue`, so the previous release stays reachable for a rollback (merge patches; the Services keep their UID and cluster IP).

## What the verifier checks
- Six requests to `{{app}}` all answer `green-{{v2}}`; six requests to `{{app}}-preview` all answer `blue-{{v1}}`.
- Guards: blue unchanged with 3 ready pods; 3 green pods ready; green's container, labels and replicas unchanged; both Services not re-created.

## Why shortcuts fail
- Switching production only leaves the preview slot on green: there is no tested path back to blue.
- A selector on `app` alone mixes both releases.
- Scaling blue down after the switch removes the rollback target.
