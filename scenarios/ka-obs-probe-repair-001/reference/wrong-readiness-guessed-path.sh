# Must FAIL: a guessed path (/health) is still not served by the application (404), so the pods never become Ready.
kubectl -n {{ns}} patch deployment {{app}} -p '{"spec":{"template":{"spec":{"containers":[{"name":"web","readinessProbe":{"httpGet":{"path":"/health","port":{{port}}}}}]}}}}'
