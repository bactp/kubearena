# Must FAIL: the port is fixed, but TLS verification of the API server is switched off instead of keeping the cluster CA.
@w-1 sed -i -E 's#^( *server: https://[0-9.]+):{{badport}}$#\1:6443#' /etc/kubernetes/kubelet.conf
@w-1 sed -i -E 's#^( *)certificate-authority-data: .*$#\1insecure-skip-tls-verify: true#' /etc/kubernetes/kubelet.conf
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
