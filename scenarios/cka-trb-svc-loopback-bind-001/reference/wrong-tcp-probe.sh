# Must FAIL: the probe is changed to test the pod IP; the pods turn NotReady, the endpoints disappear and the fault stays.
kubectl -n {{ns}} patch deployment {{app}} --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe","value":{"tcpSocket":{"port":{{port}}},"periodSeconds":3}}]'
