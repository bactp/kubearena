# Must FAIL: pointing the claim at the volume does not help while the volume's claimRef names another claim.
kubectl -n {{ns}} patch pvc {{app}}-claim --type merge -p '{"spec":{"volumeName":"{{app}}-vol"}}'
