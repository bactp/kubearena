# Hints
1. Compare who the policy lets in (`describe networkpolicy`) with the labels of the actual client pods (`get pods --show-labels`).
2. The port in the rule is already the container port; only the source selector is wrong.
3. Patch `allow-clients` so its single ingress rule has `from.podSelector.matchLabels.role={{cl}}`. Do not delete policies.
