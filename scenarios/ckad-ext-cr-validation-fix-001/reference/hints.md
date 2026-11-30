# Hints
1. Run `kubectl apply -f` and read the error: the API server reports the first problem. `kubectl api-resources | grep -i reserv` and `kubectl get crd <name> -o yaml` show which versions the definition really has.
2. `kubectl explain reservation.spec` (and `.spec.contact`) list field names, types and which are required; the enum for the slot is in the CRD's `openAPIV3Schema`.
3. Fix, in the file: the `apiVersion` version, `partySize` as a number, the slot value, and the name of the contact field. Then `kubectl apply -f ~/reservation-lab/booking.yaml` and `kubectl get` the resource.
