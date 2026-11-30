# A Released volume does not rebind by itself

## Root cause
Under `persistentVolumeReclaimPolicy: Retain`, deleting the bound claim leaves the PersistentVolume in phase `Released`: the data and the object are kept, but `spec.claimRef` still points at the old claim (name, namespace and UID). A new claim with the same name has a new UID, so the binder will not hand the volume to it, and the claim stays Pending.

## Approach
`kubectl describe pvc` shows nothing bound; `kubectl get pv {{app}}-vol -o yaml` shows `status.phase: Released` and the `claimRef`. Clearing the reference (`kubectl patch pv {{app}}-vol --type merge -p '{"spec":{"claimRef":null}}'`, or removing only the `uid`) makes the volume Available; the pending claim, which matches class, size and mode, binds at once and the Deployment starts.

## What the verifier checks
The claim is Bound with `volumeName: {{app}}-vol`; the Deployment is rolled out; the PV (UID, reclaim policy, path, capacity, class) and the claim (UID, spec) are unchanged.

## Why shortcuts fail
Deleting the PV removes the object that references the data. Changing the reclaim policy does not clear the stale reference (and changes the guarded policy). Setting `volumeName` on the claim does not help while the volume's `claimRef` names a different claim.
