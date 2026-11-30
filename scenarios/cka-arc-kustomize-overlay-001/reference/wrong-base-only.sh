# Must FAIL: applying the base into the namespace gives unprefixed names, 1 replica and an unusable image tag.
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/base -n {{ns}}
