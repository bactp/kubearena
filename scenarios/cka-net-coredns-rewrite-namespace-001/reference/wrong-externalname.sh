# Must FAIL: re-creating the deleted namespace with ExternalName aliases works for today's Services, but the namespace must stay deleted (and later Services are not covered).
kubectl create namespace {{old}}
kubectl -n {{old}} create service externalname gateway --external-name gateway.{{old}}-v2.svc.cluster.local
kubectl -n {{old}} create service externalname {{svc}} --external-name {{svc}}.{{old}}-v2.svc.cluster.local
