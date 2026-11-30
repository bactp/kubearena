# Hints
1. Same-node traffic works, so the pods are fine. How does the network plugin send a packet from a pod on `cp-1` to a pod on `w-1`? Compare `ip route` on `cp-1` with what you would expect from an overlay.
2. The plugin is Calico. Its pod address pool (`kubectl get ippools.crd.projectcalico.org -o yaml`) decides whether traffic between nodes is encapsulated, and how.
3. Without encapsulation the packets carry pod addresses, which the VM network does not deliver; IP-in-IP is dropped too. Set `vxlanMode: Always` on the pool.
