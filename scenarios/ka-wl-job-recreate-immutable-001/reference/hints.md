# Hints
1. Try `kubectl patch` on the Job and read the error message. Which fields of a Job can be changed after creation?
2. Export the Job with `kubectl get job NAME -o yaml`, remove the server-generated fields (`status`, `uid`, `resourceVersion`, `creationTimestamp`, the auto-generated selector and `controller-uid` labels), edit the numbers.
3. `kubectl replace --force -f FILE` deletes the old object and creates the new one in one step.
4. Check the labels of the new Job against the old ones before you delete anything.
