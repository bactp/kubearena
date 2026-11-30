The node agent `{{name}}` is meant to run as a **static pod on the worker `w-1` only** (namespace `{{ns}}`; the API shows such a pod as the mirror pod `{{name}}-w-1`). Somebody rolled it out by hand, and now `kubectl -n {{ns}} get pods -o wide` shows the agent running on the control plane node instead, and not at all on `w-1`.

Find out why (`ssh w-1` and `ssh cp-1`, you have sudo on both) and fix it so that:

- `{{name}}-w-1` runs and is Ready as a static pod started by the kubelet of `w-1`;
- the agent no longer runs on `cp-1`.

The kubelet configuration of every node is managed by the platform team and must not be changed, and the other static pods on `w-1` must keep running. Creating the pod through the API is not a solution.
