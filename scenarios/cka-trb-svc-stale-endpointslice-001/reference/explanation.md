# Service without a selector

## Approach
The Service was created without a selector, so the EndpointSlice controller creates no endpoints for it and requests to its ClusterIP have nowhere to go. `kubectl describe service` shows `Selector: <none>` and `Endpoints: <none>`. Adding the selector `app={{app}}` (the label of the Deployment's pods) makes the controller create and maintain a slice with the pod IPs, also when the pods are replaced.

## What the verifier checks
Eight requests in a row from the platform's probe pod return the page; the Service selects `app={{app}}` and has two ready endpoints on 8080. Guards: Service UID, ClusterIP and ports unchanged, Deployment unchanged.

## Why shortcuts fail
A selector on a label the pods do not carry (for example `name`) leaves the Service without endpoints. Recreating the Service with `kubectl expose` works but changes the ClusterIP the clients use.
