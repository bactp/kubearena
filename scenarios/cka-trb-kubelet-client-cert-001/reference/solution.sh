# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 journalctl -u kubelet --no-pager -n 30
@w-1 ls -l /var/lib/kubelet/pki
@w-1 ln -sfn "$(ls -1 /var/lib/kubelet/pki/kubelet-client-20*.pem | tail -n1)" /var/lib/kubelet/pki/kubelet-client-current.pem
@w-1 openssl x509 -in /var/lib/kubelet/pki/kubelet-client-current.pem -noout -subject -enddate
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
