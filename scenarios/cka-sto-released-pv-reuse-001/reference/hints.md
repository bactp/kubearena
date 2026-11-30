# Hints
1. Compare the claim and the volume: `kubectl get pv` shows the volume's STATUS and the CLAIM it remembers. What does that status mean for a volume with the Retain policy?
2. A Released volume is not offered to other claims, because its `spec.claimRef` still names the claim it was bound to (including that claim's UID). The new claim has the same name but a different UID.
3. Clear the reference with `kubectl patch pv {{app}}-vol --type merge -p '{"spec":{"claimRef":null}}'`; the volume turns Available and the pending claim binds to it.
