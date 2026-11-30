# A kubelet that systemd refuses to start

## Approach
A stopped kubelet stops posting node status; after the grace period the node turns NotReady and the API says nothing about the reason. On the machine `systemctl status kubelet` shows the unit as masked: a mask links the unit file to `/dev/null`, so neither `start` nor `enable` works until `systemctl unmask kubelet` is run. Afterwards `systemctl enable --now kubelet` starts the service and makes it survive a reboot.

## What the verifier checks
On `w-1`: `kubelet.service` is active and enabled, and the API reports the node Ready. Guards: same Node object (UID), not cordoned, kubelet configuration unchanged.

## Why shortcuts fail
Starting without enabling leaves a service that is gone after the next boot. Deleting the node makes the kubelet register a new object with a new UID.
