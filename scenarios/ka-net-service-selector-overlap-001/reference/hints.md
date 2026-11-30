# Hints
1. `kubectl get endpoints` (or `kubectl describe service`) lists five addresses for each Service although one has three replicas and the other two. `kubectl get pods --show-labels` shows which labels the pods carry.
2. A Service selects every ready pod whose labels contain all of the selector's pairs. The shared label `app=storefront` is on all pods; a second label distinguishes the two applications.
3. Add `component: <name>` to each Service's selector with `kubectl patch service ... --type merge -p '{"spec":{"selector":{...}}}'`. Keep `app: storefront` in the selector or replace it; both give the right pods. Check the endpoints again.
