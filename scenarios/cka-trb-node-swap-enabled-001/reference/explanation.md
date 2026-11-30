# Swap and the kubelet

## Approach
By default the kubelet refuses to start on a host with swap enabled. `journalctl -u kubelet` states it; `swapon --show` confirms an active swap file, and `/etc/fstab` shows why it would return after a reboot. The repair is on the host: `swapoff -a`, delete the swap entry from `/etc/fstab`, restart the kubelet.

## What the verifier checks
No swap is active, no swap entry remains in `/etc/fstab`, the kubelet runs and the node is Ready. Guards: same Node object, not cordoned, the kubelet configuration is unchanged and does not set `failSwapOn`.

## Why shortcuts fail
Setting `failSwapOn: false` lets the kubelet start but changes the node's configuration and leaves memory accounting on a host the cluster does not support by default. `swapoff -a` without editing `/etc/fstab` is undone at the next boot.
