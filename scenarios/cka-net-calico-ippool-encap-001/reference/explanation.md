# Pod pool without encapsulation

## Root cause
The Calico IPPool `default-ipv4-ippool` was changed to `vxlanMode: Never` (with `ipipMode: Never`). Calico then routes pod traffic between nodes natively: the routes on each node send packets for the other node's pod block straight to that node's IP, with the pod addresses unchanged. The network between the virtual machines only delivers packets addressed to node IPs, so they are lost. Traffic between pods of one node never leaves the node and still works.

## Fix
Turn encapsulation back on, in a form the underlay carries: VXLAN (UDP between node IPs).
`kubectl patch ippools.crd.projectcalico.org default-ipv4-ippool --type merge -p '{"spec":{"vxlanMode":"Always"}}'`
Calico reprograms routes through `vxlan.calico` within seconds; existing pods keep their addresses.

## What the verifier checks
Pods on `cp-1` (checkout, the verifier's probe) reach the Service backed by `w-1`; a pod on `w-1` resolves the Service name (CoreDNS runs on `cp-1`) and still reaches it; the pool keeps its UID, CIDR, NAT and block size and stays the only pool; the calico-node DaemonSet, the Deployment and the Service are unchanged.

## Why shortcuts fail
IP-in-IP (`ipipMode: Always`) is encapsulation too, but the network drops IP protocol 4. Restarting calico-node reads the same pool again.
