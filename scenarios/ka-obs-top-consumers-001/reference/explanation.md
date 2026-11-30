# Finding the top consumers with the metrics API

## Approach
metrics-server scrapes the kubelets and serves current CPU and memory usage through the `metrics.k8s.io` API; `kubectl top` reads it:
```
kubectl -n {{ns}} top pods --sort-by=cpu
kubectl -n {{ns}} top pods --sort-by=memory
```
`{{pre}}-{{cpu}}` runs a busy loop (it uses its whole CPU limit, hundreds of millicores; the others use about 0m). `{{pre}}-{{mem}}` keeps about 180Mi in a memory-backed volume, which counts towards its working set. Write the two names to `~/top/cpu.txt` and `~/top/memory.txt`.

## What the verifier checks
The two files on `base` contain exactly the two pod names; the StatefulSet, the two pods (by UID) and the `{{pre}}-{{decoy}}` pod are unchanged.

## Why shortcuts fail
All StatefulSet pods share one spec, so the pod specs do not tell which one is busy. `{{pre}}-{{decoy}}` has by far the largest requests and limits but is idle: reading `kubectl describe node` (allocated resources) instead of usage points at the wrong pod. Deleting the busy pod changes its UID (the StatefulSet re-creates it), which the task forbids.
