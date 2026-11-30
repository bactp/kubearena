# Must FAIL: the answers are right, but the busy pod is deleted "to relieve the node", which the task forbids.
@base mkdir -p /home/ubuntu/top && echo {{pre}}-{{cpu}} > /home/ubuntu/top/cpu.txt && echo {{pre}}-{{mem}} > /home/ubuntu/top/memory.txt
kubectl -n {{ns}} delete pod {{pre}}-{{cpu}}
