# Must FAIL: cluster-admin makes the reads work but gives far more than read access (least-privilege guard).
kubectl create clusterrolebinding beacon-admin-a --clusterrole=cluster-admin --serviceaccount={{ns}}:viewer
kubectl create clusterrolebinding beacon-admin-b --clusterrole=cluster-admin --serviceaccount={{ns}}-b:viewer
