Deployment `{{app}}` in namespace `{{ns}}` runs two containers, `app` and `proxy`. Support wants two facts about what
the container named **`app`** has logged since it started:

1. how many lines at level `WARN` it logged, and
2. the error code those WARN lines carry.

Record them in a ConfigMap named `findings` in namespace `{{ns}}` with the keys `warnings` (the number) and `code`.

Constraints:
- Only read; do not modify the Deployment.
