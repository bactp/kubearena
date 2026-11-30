# AND versus OR in a NetworkPolicy peer

## Root cause
`from` lists two peers: `- namespaceSelector: {env: prod}` and `- podSelector: {role: api}`. Each list entry is a separate allow rule, so the policy admits *every* pod of an env=prod namespace (the batch pod) *or* any role=api pod of the policy's own namespace (`{{ns}}`). A `podSelector` without a `namespaceSelector` only looks at the policy's namespace.

## Fix
Put both selectors in the same entry (one dash):
```yaml
from:
  - namespaceSelector: {matchLabels: {env: prod}}
    podSelector: {matchLabels: {role: api}}
```
Now a pod is admitted only if both match.

## What the verifier checks
The prod api pod gets HTTP 200; the prod batch pod, the api pod of `{{ns}}` and the api pod of the staging namespace are blocked. The policy keeps its UID and podSelector; namespace and client labels are unchanged.

## Why shortcuts fail
Removing one of the peers either blocks the legitimate client or keeps the batch pod admitted. Appending a correct combined peer next to the old ones changes nothing, because peers are ORed. Deleting the policy opens the service to everyone.
