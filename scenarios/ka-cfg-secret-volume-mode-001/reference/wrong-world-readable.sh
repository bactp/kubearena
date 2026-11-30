# Must FAIL: the app can read the file because the mode is 0444, i.e. readable by everyone (least-access guard).
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0/secret/defaultMode","value":292}]'
