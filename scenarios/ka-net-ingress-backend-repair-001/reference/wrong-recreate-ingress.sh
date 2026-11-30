# Must FAIL: a correct Ingress, but the original object was deleted and re-created (identity guard).
kubectl -n {{ns}} delete ingress {{app}}
kubectl -n {{ns}} create ingress {{app}} --class={{class}} --rule="{{app}}.{{ns}}.kubearena.example/*={{app}}:http"
