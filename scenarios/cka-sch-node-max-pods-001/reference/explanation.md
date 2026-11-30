# Pod capacity of a node

## Approach
The scheduler refuses a node that already has as many pods as it advertises (`Too many pods`). The node's `pods` capacity comes from the kubelet's `maxPods` (default 110). `kubectl describe node w-1` shows a very low `pods` under Allocatable, and `/var/lib/kubelet/config.yaml` has the `maxPods` line behind it. The kubelet reads its configuration only at start, so after the edit it has to be restarted; then the node advertises the new capacity and the Pending pods are scheduled.

## What the verifier checks
The kubelet is active and all 6 replicas of the Deployment are available (removing `maxPods` or raising it high enough both work). Guards: Deployment spec unchanged (no scale-down or selector change), the other kubelet settings unchanged.

## Why shortcuts fail
Scaling down hides the symptom and changes the workload's request. Editing the file without restarting the kubelet leaves the old capacity in force.
