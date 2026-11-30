# Must FAIL: image built, pushed and rolled out, but never exported with podman save.
@base podman pull base:5000/{{app}}:{{oldtag}}
@base mkdir -p /root/{{app}}-rebuild && printf 'FROM base:5000/{{app}}:{{oldtag}}\nENV MODE={{mode}}\nUSER {{uid}}\n' > /root/{{app}}-rebuild/Containerfile
@base podman build -t base:5000/{{app}}:{{newtag}} /root/{{app}}-rebuild
@base podman push base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} set image deployment/{{app}} web=base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
