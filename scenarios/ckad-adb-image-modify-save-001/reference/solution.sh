# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base podman pull base:5000/{{app}}:{{oldtag}}
@base mkdir -p /root/{{app}}-rebuild && printf 'FROM base:5000/{{app}}:{{oldtag}}\nENV MODE={{mode}}\nUSER {{uid}}\n' > /root/{{app}}-rebuild/Containerfile
@base podman build -t base:5000/{{app}}:{{newtag}} /root/{{app}}-rebuild
@base podman push base:5000/{{app}}:{{newtag}}
@base podman save -o /home/ubuntu/export/{{app}}-{{newtag}}.tar base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} set image deployment/{{app}} web=base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
