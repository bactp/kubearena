# Must FAIL: the file is corrected but the kubelet, which reads its kubeconfig only at start, is not restarted.
@w-1 sed -i -E 's#^( *server: https://[0-9.]+):{{badport}}$#\1:6443#' /etc/kubernetes/kubelet.conf
@w-1 sleep 40
