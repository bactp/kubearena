Node `w-1` is supposed to run a static pod called `{{name}}` in namespace `{{ns}}` (the kubelet starts it from a manifest on the node; the API shows it as the mirror pod `{{name}}-w-1`). `kubectl -n {{ns}} get pods` shows nothing.

Find out on the node (`ssh w-1`, you have sudo there) why not and repair it so that the pod `{{name}}-w-1` runs and is Ready. It must stay a static pod defined by the manifest on the node: a pod you create through the API is not what is wanted. Only the cluster's pinned images are available (no internet).
