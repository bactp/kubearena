# A pod that was told to use a different resolver

## Root cause
The client's pod template sets `dnsPolicy: None` and a `dnsConfig` with the nameserver `192.0.2.53`, an address nobody serves. The pod's `/etc/resolv.conf` therefore never contains the cluster DNS Service, and `{{svc}}` cannot be resolved (no search suffix `{{ns}}.svc.cluster.local` either).

## Approach
`kubectl exec deployment/client -- cat /etc/resolv.conf` shows the bogus nameserver. Patch the Deployment: `dnsPolicy: ClusterFirst` and remove `dnsConfig`. The pod is replaced, receives the cluster DNS settings and resolves the short name.

## What the verifier checks
The latest client log lines are successful requests and contain no failures; the client's image/command and the backend Deployment and Service are unchanged.

## Why shortcuts fail
`dnsPolicy: Default` uses the node's resolver, which cannot resolve cluster Service names. Removing only `dnsConfig` is rejected because `dnsPolicy: None` requires at least one nameserver.
