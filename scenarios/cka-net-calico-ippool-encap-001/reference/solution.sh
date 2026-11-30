# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
kubectl -n {{ns}} get pods -o wide
kubectl get ippools.crd.projectcalico.org -o yaml
kubectl patch ippools.crd.projectcalico.org default-ipv4-ippool --type merge -p '{"spec":{"vxlanMode":"Always"}}'
@cp-1 timeout 150 bash -c 'until ip route | grep -q "vxlan.calico"; do sleep 3; done'
