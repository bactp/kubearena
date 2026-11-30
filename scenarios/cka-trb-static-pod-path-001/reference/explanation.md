# A static pod on the wrong node and in the wrong directory

## Approach
Static pods are files in the directory a kubelet's `staticPodPath` names; the API only shows read-only mirror pods `<name>-<node>`. On `w-1` the managed kubelet configuration sets `staticPodPath: /etc/kubernetes/{{dir}}` (another static pod, `{{other}}`, runs from there), but the agent manifest was copied to `/etc/kubernetes/manifests`, which this kubelet ignores. The same manifest was also copied to `cp-1`, whose kubelet does watch `/etc/kubernetes/manifests`, so the agent runs on the control plane. The fix is file placement only: move the manifest into `/etc/kubernetes/{{dir}}` on `w-1` and delete it from `/etc/kubernetes/manifests` on `cp-1`.

## What the verifier checks
`{{name}}-w-1` is Ready and owned by the Node (a mirror pod), its manifest is in `/etc/kubernetes/{{dir}}` on `w-1`; there is no `{{name}}-cp-1` pod and no manifest naming the agent in `cp-1`'s manifest directory. Guards: both kubelet configuration files are byte-identical to the start, the kubelet on `w-1` is active and enabled, `{{other}}-w-1` is still Ready, and the four control-plane manifests on `cp-1` are unchanged.

## Why shortcuts fail
Pointing the worker kubelet back at `/etc/kubernetes/manifests` changes managed configuration and makes `{{other}}` disappear. Deleting the mirror pod on `cp-1` does nothing lasting: the kubelet recreates it from the file. A pod created through the API is not a static pod and leaves the manifest ignored.
