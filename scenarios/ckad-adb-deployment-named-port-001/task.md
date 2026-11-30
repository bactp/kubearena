Namespace `{{ns}}` runs the first version of the `{{app}}` API as a hand-made ReplicaSet, `{{app}}-v1`. It is being replaced by a Deployment. The ReplicaSet `{{app}}-v1` and its pods must keep running untouched until a later cut-over, and the Service `{{app}}`, which is already prepared for the new version, must not be modified.

Create a Deployment named `{{app}}` in `{{ns}}`:

- 3 replicas of a container named `api`, image `registry.k8s.io/e2e-test-images/agnhost:2.53`, with the arguments `netexec --http-port={{port}}`;
- its pods are the ones the Service `{{app}}` sends traffic to: look at the Service to see which pod labels it selects and which container port it targets, and declare that port on the container;
- the Deployment must not take ownership of, or scale, the existing ReplicaSet `{{app}}-v1`;
- during an update it never drops below 3 available pods and starts at most one extra pod at a time;
- a new pod only counts as available after it has been ready for {{minready}} seconds;
- at most {{history}} old ReplicaSets are kept for rollbacks.

When you are done, `http://{{app}}.{{ns}}.svc.cluster.local/hostname` answers with the name of a pod of the new Deployment.
