The node is under pressure and the team suspects workloads in namespace `{{ns}}`. The cluster runs metrics-server.

Using the resource metrics of the cluster (what the pods **actually use** right now, not what they request), find:
1. the pod in `{{ns}}` that uses the most **CPU**;
2. the pod in `{{ns}}` that uses the most **memory**.

On your workstation, write the name of the first pod to `/home/ubuntu/top/cpu.txt` and the name of the second pod to `/home/ubuntu/top/memory.txt` (only the pod name in each file, for example `my-pod-1`).

Do not delete, restart or modify any pod or workload in `{{ns}}`.
