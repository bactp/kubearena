# Local traffic policies with endpoints on one node

## Root cause
The Service sets `internalTrafficPolicy: Local` and `externalTrafficPolicy: Local`. With `Local`, kube-proxy on a node only uses endpoints *on that node*. All endpoints run on `w-1`, so:
- a pod on `cp-1` calling the ClusterIP gets nothing (internal policy);
- a connection to `cp-1:{{np}}` is dropped (external policy); `w-1:{{np}}` works.

`Local` is meant for node-local agents (DaemonSets) and for preserving the client source IP; it requires endpoints on every node that receives traffic.

## Fix
`kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"internalTrafficPolicy":"Cluster","externalTrafficPolicy":"Cluster"}}'`

## What the verifier checks
The monitor pod on `cp-1` gets the page through the Service name; `curl http://cp-1:{{np}}/` from `base` answers three times in a row; `w-1:{{np}}` and a pod on `w-1` still work; the Deployments and the Service identity (UID, ClusterIP, type, selector, node port) are unchanged.

## Why shortcuts fail
Fixing only one of the two policies leaves one path broken. Moving the application onto the control-plane node changes the Deployment, which the task forbids.
