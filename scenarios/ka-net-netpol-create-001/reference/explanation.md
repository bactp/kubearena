# NetworkPolicies from scratch

## Approach
One `default-deny` policy (empty `podSelector`, `policyTypes: [Ingress]`) isolates every pod. Two further policies re-open exactly `front -> api` and `api -> db`, selecting the destination tier and admitting the source tier on port {{port}} (the container port, after Service translation).

## What the verifier checks
HTTP probes from each tier pod to each other tier: two must succeed with the right body, four must be blocked. The Deployments and Services must be unchanged.

## Why shortcuts fail
Allow-only policies leave `front` unrestricted (`api -> front` still works); an `ipBlock` of `0.0.0.0/0` matches every pod IP; default-deny alone breaks the two required flows.
