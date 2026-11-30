# A container runtime that cannot read its configuration

## Approach
The kubelet cannot talk to a stopped runtime and reports the node NotReady with a runtime error. `journalctl -u containerd` shows that containerd exits on start because `/etc/containerd/config.toml` is not valid TOML and names the line: `SystemdCgroup = ture` is not a boolean. After correcting it the runtime has to be restarted. The node's kubelet uses the systemd cgroup driver, so the runtime must keep `SystemdCgroup = true`.

## What the verifier checks
containerd is active and enabled, the configuration has `SystemdCgroup = true`, `ctr` can list containers, and the node is Ready. Guards: same Node object, not cordoned, kubelet configuration unchanged.

## Why shortcuts fail
Regenerating the stock configuration (`containerd config default`) starts the runtime but sets `SystemdCgroup = false`, which no longer matches the kubelet. Restarting only the kubelet does not bring back a runtime that cannot start.
