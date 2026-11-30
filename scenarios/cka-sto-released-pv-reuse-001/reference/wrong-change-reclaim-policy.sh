# Must FAIL: changing the policy does not clear the stale claimRef; the volume stays Released and the guard sees the policy change.
kubectl patch pv {{app}}-vol --type merge -p '{"spec":{"persistentVolumeReclaimPolicy":"Delete"}}'
