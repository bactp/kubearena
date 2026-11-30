# Hints
1. `kubectl describe pod` shows the scheduler's reason. The claim is Pending and the pod finds no volume it can use: look at which volumes exist for the claim's class and where they say they can be used.
2. `kubectl get pv {{app}}-pv -o yaml`: a `local` volume must name the node that holds the directory in `nodeAffinity`. Compare the value with `kubectl get nodes --show-labels` (label `kubernetes.io/hostname`).
3. `nodeAffinity` of a PersistentVolume cannot be edited. With reclaim policy `Retain`, deleting the PV object does not touch the files: delete the volume and create it again with the right node. The waiting claim binds to it on its own.
