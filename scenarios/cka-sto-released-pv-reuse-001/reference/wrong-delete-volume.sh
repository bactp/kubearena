# Must FAIL: the volume object (and the reference to the retained data) is deleted; the claim cannot bind.
kubectl delete pv {{app}}-vol
