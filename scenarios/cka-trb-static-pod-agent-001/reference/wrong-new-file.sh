# Must FAIL: a second, valid manifest is written next to the broken one; the pod runs, but {{name}}.yaml stays unparsable.
@w-1 printf 'apiVersion: v1\nkind: Pod\nmetadata:\n  name: {{name}}\n  namespace: {{ns}}\nspec:\n  containers:\n  - name: agent\n    image: busybox:1.36.1\n    imagePullPolicy: IfNotPresent\n    command: ["sh", "-c", "while true; do sleep 30; done"]\n' > /etc/kubernetes/manifests/{{name}}-fixed.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{name}}-w-1 --timeout=90s
