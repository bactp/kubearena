# Must FAIL: recreating from scratch drops the team label.
kubectl replace --force -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-nolabel.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=150s
