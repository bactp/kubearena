# Must FAIL: the CRD is deleted, which deletes every stored Ticket (and the CRD UID).
kubectl delete crd tickets.{{grp}}.kubearena.example
