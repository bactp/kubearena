The `{{app}}` application in namespace `{{ns}}` is unreachable through its Service: other pods that call `http://{{app}}.{{ns}}.svc.cluster.local/` get "connection refused", although `kubectl get pods` shows both pods Running and Ready.

Find out why and repair it, so that every request to the Service from other pods returns the application's page.

The Service `{{app}}` must stay as it is (clients rely on it), and the Deployment keeps its two replicas, its image, its command and its readiness probe.
