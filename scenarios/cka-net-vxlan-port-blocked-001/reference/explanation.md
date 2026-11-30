# VXLAN dropped by a host filter

## Root cause
Calico in this cluster carries pod traffic between nodes inside VXLAN (UDP port 4789 between the node addresses). A "hardening" unit, `{{unit}}.service` on `w-1`, inserts `iptables -t raw -I PREROUTING -p udp --dport 4789 -j DROP` at boot. Every encapsulated packet arriving at `w-1` is dropped before Calico or kube-proxy see it. Pods on `w-1` still talk to each other (no encapsulation); pods on `cp-1` get no answer. Nodes stay Ready, because the kubelet and BGP use other ports.

## Fix
`systemctl disable --now {{unit}}.service` (its ExecStop deletes the rule), or delete the rule and remove or disable the unit. Check with `iptables-save | grep 4789`.

## What the verifier checks
Pods on `cp-1` (the `frontend` pod and the verifier's probe) reach the Service again; no rule for port 4789 is left on `w-1`; the unit no longer installs one at boot; the pod on `w-1` still works; the Deployments, the Service, the Calico IPPool and the calico-node DaemonSet are unchanged.

## Why shortcuts fail
Deleting the rule only comes back at the next boot. Disabling the unit without stopping it leaves the rule active. Moving the application to `cp-1` changes a Deployment and leaves the node broken.
