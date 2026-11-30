# Hints
1. Same-node traffic works, cross-node traffic does not. How does this cluster's network plugin carry pod traffic between nodes? (`ip -d link show` on a node, or the Calico IPPool.)
2. Calico encapsulates pod traffic between nodes in VXLAN, which is UDP port 4789. Look at the packet filter on `w-1`, all tables: `sudo iptables-save | grep 4789`.
3. A systemd unit inserts a DROP rule for that port. Stop and disable it (its stop action removes the rule) and make sure nothing re-creates the rule at boot.
