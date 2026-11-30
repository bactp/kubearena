#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
PLURAL="$(echo "$KA_P_KIND" | tr 'A-Z' 'a-z')s"
GROUP="$KA_P_GRP.kubearena.example"
kubectl create namespace "$KA_P_NS"
cat <<EOF | kubectl apply -f -
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: $PLURAL.$GROUP
spec:
  group: $GROUP
  scope: Namespaced
  names:
    kind: $KA_P_KIND
    plural: $PLURAL
    singular: $(echo "$KA_P_KIND" | tr 'A-Z' 'a-z')
    shortNames: [$KA_P_SHORT]
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              properties:
                phase: {type: string}
                size: {type: integer}
EOF
kubectl wait --for=condition=Established "crd/$PLURAL.$GROUP" --timeout=60s
for i in 1 2 3 4; do
  if [ "$i" -le "$KA_P_NREADY" ]; then phase=Ready; else phase=Pending; fi
  cat <<EOF | kubectl apply -f -
apiVersion: $GROUP/v1
kind: $KA_P_KIND
metadata: {name: item-$i, namespace: $KA_P_NS}
spec: {phase: $phase, size: $((i * 10))}
EOF
done
