# Must FAIL: supplementalGroups adds a group to the process but does not change the group of the mounted files (still root:root, 0440), so the read is still denied.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"add","path":"/spec/template/spec/securityContext/supplementalGroups","value":[{{uid}}]}]'
