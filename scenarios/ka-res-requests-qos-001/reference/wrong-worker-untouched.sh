# Must FAIL: the worker is only inspected and stays BestEffort.
kubectl -n {{ns}} get pods -l role=worker -o jsonpath={.items[*].status.qosClass}
