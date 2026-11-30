# Must FAIL: deleting the global policy lets everything in again, including the guest namespace.
kubectl delete globalnetworkpolicies.crd.projectcalico.org isolate-guests
