# A static pod that never starts

## Approach
The kubelet runs the pods defined by files in its `staticPodPath` (`/etc/kubernetes/manifests`) and publishes a read-only mirror pod named `<name>-<node>` in the API. When the file cannot be parsed, the pod simply does not exist and the only complaint is in `journalctl -u kubelet`. Correcting the indentation in the manifest is enough: the kubelet watches the directory and starts the pod.

## What the verifier checks
The manifest names `busybox:1.36.1`, the mirror pod `{{name}}-w-1` is Ready and owned by the Node, and the manifest is still in the static pod directory. Guard: kubelet configuration unchanged.

## Why shortcuts fail
A pod created with `kubectl` can have the same name, but it is not a mirror pod (no Node owner) and the manifest stays broken. Writing a second, valid manifest next to the broken one starts the pod too, but the manifest named in the task is still unparsable.
