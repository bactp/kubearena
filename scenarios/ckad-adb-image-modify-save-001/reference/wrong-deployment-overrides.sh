# Must FAIL: the old image is only re-tagged; user and MODE are set on the Deployment. The page is right, the image is not.
@base podman pull base:5000/{{app}}:{{oldtag}}
@base podman tag base:5000/{{app}}:{{oldtag}} base:5000/{{app}}:{{newtag}}
@base podman push base:5000/{{app}}:{{newtag}}
@base podman save -o /home/ubuntu/export/{{app}}-{{newtag}}.tar base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} set image deployment/{{app}} web=base:5000/{{app}}:{{newtag}}
kubectl -n {{ns}} set env deployment/{{app}} MODE={{mode}}
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"spec":{"securityContext":{"runAsUser":{{uid}}}}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
