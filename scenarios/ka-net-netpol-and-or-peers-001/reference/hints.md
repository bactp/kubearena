# Hints
1. Read `from` of the policy item by item. How many peers does it have, and what does each one admit on its own?
2. Separate entries of `from` are alternatives (OR). Selectors written inside the *same* entry must all match (AND).
3. Replace the two peers with one peer that has both `namespaceSelector` (env=prod) and `podSelector` (role=api).
