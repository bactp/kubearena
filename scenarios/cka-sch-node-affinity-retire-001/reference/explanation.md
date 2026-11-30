# Node affinity: required AND, preferred weight, a preference that cannot be met

## Approach
Both workers are in the pool `{{pool}}`; the one with SSDs (`{{retiring}}`) is generation `gen1` and must be avoided; the control plane is in pool `system`. One required `nodeSelectorTerm` with two expressions (`pool In [{{pool}}]`, `hwgen NotIn [gen1]`) leaves only the gen2 worker. The preferred SSD term (weight {{weight}}) can never be satisfied, which is fine: preferences only rank the nodes the required rules allow.

## What the verifier checks
All 3 pods run, only on nodes matching `pool={{pool}},hwgen!=gen1`; the rollout is complete. The Deployment uses required node affinity in which every term mentions `pool` and `hwgen` (two separate terms are ORed and would admit the gen1 node), a preferred term of weight {{weight}} for `disktype=ssd`, and neither `nodeSelector` nor `nodeName`. Guards: node labels of every node are unchanged and exactly one gen1 node exists.

## Why shortcuts fail
Splitting the rule into two terms ORs them; a `nodeSelector` places the pods correctly but is not what was asked; relabelling the retiring node breaks the label guard.
