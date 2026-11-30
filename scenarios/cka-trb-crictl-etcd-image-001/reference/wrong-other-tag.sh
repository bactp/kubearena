# Must FAIL: the manifest gets another tag that is not on the node, so the image still cannot be used.
@cp-1 sed -i -E 's#^( *image: registry.k8s.io/etcd:).*$#\13.5.0-0#' /etc/kubernetes/manifests/etcd.yaml
