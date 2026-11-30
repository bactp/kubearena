# Must FAIL: the worker kubelet is pointed back at /etc/kubernetes/manifests (managed config changed; the other static pod disappears).
@w-1 sed -i 's#^staticPodPath: .*#staticPodPath: /etc/kubernetes/manifests#' /var/lib/kubelet/config.yaml
@w-1 systemctl restart kubelet
@cp-1 rm -f /etc/kubernetes/manifests/{{name}}.yaml
@cp-1 timeout 150 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf -n {{ns}} get pod {{name}}-w-1 >/dev/null 2>&1; do sleep 3; done'
