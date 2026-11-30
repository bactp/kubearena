# Must FAIL: a ClusterRole bound by hand to the two known ServiceAccounts: they can read, but the built-in view role was not extended.
kubectl create clusterrole beacon-reader --verb=get,list,watch --resource=beacons.{{grp}}.kubearena.example
kubectl create clusterrolebinding beacon-reader-a --clusterrole=beacon-reader --serviceaccount={{ns}}:viewer
kubectl create clusterrolebinding beacon-reader-b --clusterrole=beacon-reader --serviceaccount={{ns}}-b:viewer
