# Hints
1. `kubectl -n {{ns}} describe pod <a Pending pod>` names the reason; then `kubectl describe node w-1` and compare the `pods` figure under Capacity/Allocatable with the pods that run there.
2. The node reports a pod capacity far below the kubelet's default of 110. The kubelet takes it from its configuration file (see `--config` in `systemctl cat kubelet`).
3. Remove the `maxPods` line (or raise it) in `/var/lib/kubelet/config.yaml` and restart the kubelet: the file is read only at start.
