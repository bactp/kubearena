# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} top pods --sort-by=cpu
kubectl -n {{ns}} top pods --sort-by=memory
@base mkdir -p /home/ubuntu/top && echo {{pre}}-{{cpu}} > /home/ubuntu/top/cpu.txt && echo {{pre}}-{{mem}} > /home/ubuntu/top/memory.txt && chown -R ubuntu:ubuntu /home/ubuntu/top
