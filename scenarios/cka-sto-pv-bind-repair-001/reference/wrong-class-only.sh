# Must FAIL: only the class is corrected; the capacity still mismatches.
kubectl patch pv {{app}}-vol -p '{"spec":{"storageClassName":"{{sc}}"}}'
