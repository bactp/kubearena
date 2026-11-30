# Must FAIL: encapsulation is switched back on, but as IP-in-IP, which the network between the nodes drops.
kubectl patch ippools.crd.projectcalico.org default-ipv4-ippool --type merge -p '{"spec":{"ipipMode":"Always"}}'
@cp-1 sleep 45
