# Fix a custom resource that fails validation

## Approach
`kubectl api-resources` / `kubectl get crd -o yaml` show that only `v1` exists; `kubectl explain reservation.spec` shows `partySize` is an integer, `slot` is an enum (`lunch`, `dinner`) and `contact.email` is required (the manifest says `mail`). With those four corrections the manifest applies.

## What the verifier checks
The Reservation exists with the served `v1` version, party size as an integer, slot `dinner`, the e-mail address and the original notes; the CRD's `spec` is unchanged.

## Why shortcuts fail
Removing the validation from the CRD changes the definition and still leaves a string party size and a missing e-mail; another party size, slot or object name fails the value checks.
