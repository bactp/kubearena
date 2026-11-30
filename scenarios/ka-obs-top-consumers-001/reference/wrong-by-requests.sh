# Must FAIL: the pod with the largest requests (kubectl describe node) is not the one that uses the most.
kubectl -n {{ns}} get pods -o custom-columns=NAME:.metadata.name,CPU:.spec.containers[0].resources.requests.cpu,MEM:.spec.containers[0].resources.requests.memory
@base mkdir -p /home/ubuntu/top && echo {{pre}}-{{decoy}} > /home/ubuntu/top/cpu.txt && echo {{pre}}-{{decoy}} > /home/ubuntu/top/memory.txt
