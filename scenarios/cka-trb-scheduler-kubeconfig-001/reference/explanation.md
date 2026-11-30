# Scheduler that cannot load its kubeconfig

## Approach
Pods that stay `Pending` and carry no `FailedScheduling` event were never looked at by a scheduler. `kubectl -n kube-system get pods` shows `kube-scheduler-cp-1` restarting. Its log (under `/var/log/pods/kube-system_kube-scheduler-*` on `cp-1`, or via `kubectl logs`) says that the kubeconfig named by `--kubeconfig` cannot be read. The static pod manifest mounts exactly one file, `/etc/kubernetes/scheduler.conf`, so the flag has to name that file. Editing the manifest is enough: the kubelet watches the directory and recreates the pod.

## What the verifier checks
The flag is back at `/etc/kubernetes/scheduler.conf`, the scheduler container is Ready and both replicas of the Deployment are Ready (all asked on `cp-1` with `admin.conf`). Guards: the manifest still has its other flags, `scheduler.conf` is untouched, and the Deployment has no `nodeName`.

## Why shortcuts fail
Setting `nodeName` makes the pods run but leaves the cluster without a scheduler. Copying the file to the wrong path does not help because the pod mounts only the original path. Moving the manifest away removes the scheduler entirely.
