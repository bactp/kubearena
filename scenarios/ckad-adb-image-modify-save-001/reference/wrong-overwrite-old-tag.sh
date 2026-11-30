# Must FAIL: the new image is right, but it is also pushed over the old tag (other teams' deployments would change).
@base podman pull base:5000/{{app}}:{{oldtag}}
@base mkdir -p /root/{{app}}-rebuild && printf 'FROM base:5000/{{app}}:{{oldtag}}\nENV MODE={{mode}}\nUSER {{uid}}\n' > /root/{{app}}-rebuild/Containerfile
@base podman build -t base:5000/{{app}}:{{newtag}} -t base:5000/{{app}}:{{oldtag}} /root/{{app}}-rebuild
@base podman push base:5000/{{app}}:{{newtag}}
@base podman push base:5000/{{app}}:{{oldtag}}
@base podman save -o /home/ubuntu/export/{{app}}-{{newtag}}.tar base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} set image deployment/{{app}} web=base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
