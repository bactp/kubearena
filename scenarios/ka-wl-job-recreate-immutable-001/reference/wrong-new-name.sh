# Must FAIL: a second Job under another name leaves Job {{job}} untouched.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-newname.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}}-v2 --timeout=150s
