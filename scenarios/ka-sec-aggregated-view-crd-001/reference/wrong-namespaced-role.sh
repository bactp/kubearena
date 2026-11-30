# Must FAIL: a Role and RoleBinding in one namespace only; the other namespace and the view role are untouched.
kubectl -n {{ns}} create role beacon-reader --verb=get,list,watch --resource=beacons.{{grp}}.kubearena.example
kubectl -n {{ns}} create rolebinding beacon-reader --role=beacon-reader --serviceaccount={{ns}}:viewer
