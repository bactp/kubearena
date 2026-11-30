# Hints
1. Neither a PersistentVolume nor a claim can be created with `kubectl create`; use `kubectl explain pv.spec` and `kubectl explain pvc.spec` while you write YAML.
2. A claim binds to a volume only if class, access modes and size fit (the volume must be at least as large as the request). A claim that names no class gets the default class.
3. `kubectl get pv,pvc` shows the binding. The PV is cluster-scoped; the claim and the Pod are in `{{ns}}`.
4. If the claim stays Pending, run `kubectl describe pvc` and compare the volume's class with the claim's.
