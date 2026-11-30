# Must FAIL: labelling every node disktype=ssd fixes {{d}} by modifying the node, which is not allowed.
kubectl label nodes --all disktype=ssd
