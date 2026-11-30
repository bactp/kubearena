# Kubernetes reference notes for the H1 harness

General Kubernetes facts, written from the upstream documentation. They must never contain the solution of a
benchmark scenario (tests/test_h1.py checks that no scenario id, generated name or reference command appears here).
Each section: a `## title`, a `tags:` line used for retrieval, then the note.

## Working without a terminal
tags: edit patch sed heredoc apply interactive tty vim export yaml dry-run
- There is no tty: `kubectl edit`, `vim`, `less` cannot work. Change objects with `kubectl patch` (merge, json or strategic),
  `kubectl set image|env|resources|serviceaccount`, `kubectl label|annotate|scale`, or export, edit and apply:
  `kubectl get deploy x -o yaml > /tmp/x.yaml`, then `sed -i` or a here-document, then `kubectl apply -f /tmp/x.yaml`.
- Generate a manifest instead of writing it by hand: `kubectl create deployment|service|configmap|secret|role|... --dry-run=client -o yaml`.
- Each command runs in a fresh shell: files under /tmp persist on that host, variables and `cd` do not.
- `kubectl explain <kind>.<field> --recursive` shows the schema of the cluster's own API version.

## Services and endpoints
tags: service endpoints endpointslice selector targetport port clusterip nodeport label no endpoints
- A Service sends traffic to pods whose labels match ALL keys of `spec.selector`. No matching ready pod: no endpoints.
- `port` is the Service port; `targetPort` is the container port (number or the container port's name). A wrong
  targetPort gives endpoints but connection refused.
- Check with `kubectl get endpointslices -l kubernetes.io/service-name=<svc>` and `kubectl get pods --show-labels`.
- Only Ready pods are endpoints: a failing readiness probe removes a pod from the Service.
- NodePort range is 30000-32767 by default; `type: ExternalName` has no selector and no endpoints.

## Network policies
tags: networkpolicy ingress egress podselector namespaceselector ports deny allow dns policy
- With no policy selecting a pod, all traffic is allowed. Once any policy selects a pod for a direction (Ingress or
  Egress in `policyTypes`), only what some policy allows is allowed for that direction.
- `ports` in a NetworkPolicy refer to the port on the destination POD (container port), not the Service port.
- Inside one `from`/`to` element, `podSelector` and `namespaceSelector` together mean AND (pods with those labels in
  namespaces with those labels). As two separate list elements they mean OR.
- An empty `podSelector: {}` selects every pod in the policy's namespace. Namespaces are matched by labels; every
  namespace has `kubernetes.io/metadata.name: <name>`.
- An Egress policy must allow DNS (UDP and TCP 53 to kube-dns in kube-system) or name lookups fail.

## Storage: volumes, PVC, PV
tags: pvc pv persistentvolumeclaim storageclass volume mount subpath accessmode bound pending hostpath emptydir
- A pod uses a claim through `spec.volumes[].persistentVolumeClaim.claimName` and a `volumeMounts[]` entry with the
  same volume `name`; the volume name itself is free.
- `subPath` mounts one directory or file of the volume. `readOnly: true` on the mount makes it read-only.
- A PVC stays Pending when no PV or StorageClass can satisfy size, accessModes and storageClassName. A static PV binds
  only if capacity >= request, the access mode is offered and the class names are equal (empty string = no class).
- `volumeBindingMode: WaitForFirstConsumer` keeps a claim Pending until a pod uses it: that is normal.
- Changing a PVC size needs `allowVolumeExpansion: true` on its StorageClass; most other PVC fields are immutable.
- Reclaim policy Retain keeps the PV (Released) after the claim is deleted; it must be cleaned before it binds again.

## Deployments, ReplicaSets and rollouts
tags: deployment rollout undo history revision image replicaset strategy maxsurge maxunavailable scale paused
- `kubectl rollout status|history|undo|restart|pause|resume deploy/<name>`; `undo --to-revision=N` goes back.
- `kubectl set image deploy/x <container>=<image>` changes one container; the container name must match.
- A paused Deployment does not roll out spec changes until resumed.
- `strategy.type: Recreate` stops all old pods first; RollingUpdate uses maxSurge and maxUnavailable.
- The Deployment selector is immutable and must match the pod template labels.

## Pod failure states
tags: crashloopbackoff imagepullbackoff errimagepull pending oomkilled createcontainerconfigerror init container exit code
- ImagePullBackOff / ErrImagePull: wrong image name or tag, or a missing pull secret. `kubectl describe pod` shows it.
- CrashLoopBackOff: the container starts and exits. `kubectl logs <pod> --previous` shows the last run.
- CreateContainerConfigError: a referenced ConfigMap, Secret or key does not exist.
- Pending: no node fits (resources, taints, affinity, nodeSelector, PVC). The scheduler's reason is in the events.
- OOMKilled (exit 137): memory limit too low. Exit 1/2: application error; 126/127: command not executable / not found.
- Init containers must all succeed before the app containers start.

## Probes
tags: liveness readiness startup probe httpget tcpsocket exec initialdelay failurethreshold restart
- Readiness controls Service endpoints; liveness restarts the container; startup delays the other two.
- A probe on the wrong port or path fails: liveness then restarts the pod in a loop, readiness leaves it unready.
- Probe ports refer to the container (number or named port).

## Configuration: ConfigMaps and Secrets
tags: configmap secret env envfrom volume key base64 projected immutable
- `env[].valueFrom.configMapKeyRef|secretKeyRef` takes one key; `envFrom` takes all keys. A missing key fails the pod
  unless `optional: true`.
- Secret `data` is base64; `stringData` takes plain text. `kubectl create secret generic x --from-literal=k=v`.
- Env values are read at container start: change the ConfigMap, then restart the pods (`rollout restart`).
  Mounted ConfigMap files update after a delay, except with `subPath`.

## Resources, quotas and limit ranges
tags: resources requests limits resourcequota limitrange cpu memory exceeded quota forbidden priorityclass
- A ResourceQuota on compute resources forces every new pod in the namespace to declare those requests/limits; pods
  that exceed the quota are rejected at creation (the ReplicaSet events show `exceeded quota`).
- A LimitRange sets defaults and min/max per container; out-of-range pods are rejected.
- Requests drive scheduling; limits cap use (CPU is throttled, memory over limit is OOMKilled).

## Scheduling: taints, tolerations, affinity
tags: taint toleration nodeselector affinity antiaffinity cordon drain uncordon nodename topology spread schedule
- A taint `key=value:NoSchedule` keeps pods off a node unless they tolerate it. `kubectl taint nodes n key=value:NoSchedule-` removes it.
- `nodeSelector` and required node affinity must match node labels exactly; `kubectl get nodes --show-labels`.
- `kubectl cordon` marks a node unschedulable; `drain --ignore-daemonsets --delete-emptydir-data` evicts pods;
  `uncordon` reverses it.
- Pod anti-affinity with `requiredDuringScheduling` can leave replicas Pending when there are fewer nodes than replicas.

## RBAC
tags: rbac role clusterrole rolebinding clusterrolebinding serviceaccount verbs resources apigroups can-i forbidden subresource
- `kubectl auth can-i <verb> <resource> --as=system:serviceaccount:<ns>:<sa> -n <ns>` tests a permission.
- A Role is namespaced; a ClusterRole is cluster-wide. A RoleBinding may reference a ClusterRole to grant it inside one
  namespace. Cluster-scoped resources (nodes, PVs, namespaces) need a ClusterRole and a ClusterRoleBinding.
- Core resources have apiGroup `""`; deployments are `apps`; subresources are written `pods/log`, `pods/exec`, `deployments/scale`.
- The `roleRef` of a binding is immutable: delete and recreate the binding to change it.

## ServiceAccounts and tokens
tags: serviceaccount token automount projected kubectl create token imagepullsecrets
- A pod runs as `spec.serviceAccountName` (default `default`). `automountServiceAccountToken: false` removes the token.
- `kubectl create token <sa>` issues a short-lived token; long-lived tokens are Secrets of type
  `kubernetes.io/service-account-token` with the annotation `kubernetes.io/service-account.name`.

## Security context and pod security
tags: securitycontext runasuser runasnonroot capabilities privileged readonlyrootfilesystem podsecurity psa restricted baseline seccomp
- Pod Security Admission is set by namespace labels `pod-security.kubernetes.io/enforce: baseline|restricted`.
  `restricted` needs runAsNonRoot, no privilege escalation, dropped ALL capabilities and a seccomp profile RuntimeDefault.
- `securityContext` exists at pod level (runAsUser, fsGroup) and container level (capabilities, readOnlyRootFilesystem,
  allowPrivilegeEscalation); container level wins.

## DNS
tags: dns coredns kube-dns resolve nslookup service fqdn svc cluster.local headless
- Service names resolve as `<svc>.<ns>.svc.cluster.local`; pods of a headless Service (clusterIP: None) of a
  StatefulSet as `<pod>.<svc>.<ns>.svc.cluster.local`.
- CoreDNS runs in kube-system as deployment `coredns` behind Service `kube-dns`; its config is ConfigMap `coredns`.
- Test from a pod without a tty: `kubectl run t --image=busybox:1.36 --restart=Never -- sleep 3600`, then
  `kubectl exec t -- nslookup <name>`, and delete the pod afterwards.

## StatefulSets, DaemonSets, Jobs
tags: statefulset daemonset job cronjob headless volumeclaimtemplates completions parallelism backofflimit schedule suspend
- A StatefulSet needs `serviceName` pointing to a headless Service; its PVCs come from `volumeClaimTemplates` and stay after scale-down.
- A DaemonSet runs one pod per eligible node; tolerations decide whether control-plane nodes are included.
- Job: `completions`, `parallelism`, `backoffLimit`, `activeDeadlineSeconds`; pod `restartPolicy` must be Never or OnFailure.
- CronJob: `schedule` in cron syntax, `suspend`, `concurrencyPolicy`, `successfulJobsHistoryLimit`;
  `kubectl create job x --from=cronjob/y` runs it once.

## Ingress and Gateway API
tags: ingress ingressclass path pathtype backend host tls gateway httproute
- An Ingress needs an IngressClass (`spec.ingressClassName`) handled by a controller; backend = service name + port.
- `pathType: Prefix` matches path segments; `Exact` matches the whole path.
- Gateway API: a Gateway (listeners) and HTTPRoutes attached by `parentRefs`; routes reference Services in `backendRefs`.

## Autoscaling and API versions
tags: hpa horizontalpodautoscaler autoscaling metrics-server apiversion deprecated removed api-resources api-versions convert
- `kubectl api-versions` and `kubectl api-resources` list what this cluster serves; deprecated versions disappear in later releases.
- HPA `autoscaling/v2` supports resource, pods, object and external metrics plus `behavior`; it needs requests on the target containers for CPU utilisation.
- `kubectl autoscale deploy x --min=1 --max=5 --cpu-percent=70` creates an HPA.

## Custom resources
tags: crd customresourcedefinition custom resource group version kind scope operator explain
- `kubectl get crd`, then `kubectl api-resources --api-group=<group>` and `kubectl explain <kind>` show the schema.
- A CRD's served/storage versions are in `spec.versions`; objects are created under `<group>/<version>`.

## Nodes and the kubelet
tags: node notready kubelet systemctl journalctl containerd crictl swap cgroup certificate node troubleshooting
- A NotReady node: on that node check `sudo systemctl status kubelet`, `sudo journalctl -u kubelet --no-pager | tail -50`,
  `sudo systemctl status containerd`, then `sudo crictl ps -a`.
- Kubelet config is `/var/lib/kubelet/config.yaml`, flags in `/var/lib/kubelet/kubeadm-flags.env` and the systemd
  drop-in under `/usr/lib/systemd/system/kubelet.service.d/` (or `/etc/systemd/system/...`). After a change:
  `sudo systemctl daemon-reload && sudo systemctl restart kubelet`.
- The kubelet refuses to start with swap on unless configured; `sudo swapoff -a` and remove it from /etc/fstab to persist.

## Control plane and static pods
tags: static pod manifests kube-apiserver etcd scheduler controller-manager kubeadm /etc/kubernetes control plane certificates
- kubeadm control-plane components are static pods: manifests in `/etc/kubernetes/manifests/` on the control-plane
  node. The kubelet recreates the pod after the file changes; a broken manifest means the component is down
  (check `sudo crictl ps -a` and `sudo crictl logs <id>`, since kubectl may not work while the apiserver is down).
- Certificates are in `/etc/kubernetes/pki/`; `sudo kubeadm certs check-expiration` and `sudo kubeadm certs renew`.

## etcd backup and restore
tags: etcd backup snapshot restore etcdctl endpoints cacert data-dir
- `ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key snapshot save <file>`.
- Restore writes a new data directory (`etcdutl snapshot restore <file> --data-dir <dir>`); then point the etcd static
  pod's hostPath volume at it.

## Cluster upgrade with kubeadm
tags: kubeadm upgrade plan apply version kubelet kubectl drain apt hold
- Order: upgrade kubeadm on the control plane, `sudo kubeadm upgrade plan`, `sudo kubeadm upgrade apply vX.Y.Z`,
  then kubelet and kubectl, `daemon-reload`, restart kubelet. Workers: `kubeadm upgrade node`, then kubelet.
- Packages are often held (`apt-mark unhold` before, `hold` after).

## Kustomize and Helm
tags: kustomize kustomization overlay base patches namereference helm chart values release upgrade rollback
- `kubectl kustomize <dir>` renders; `kubectl apply -k <dir>` applies. Overlays reference bases in `resources:` and
  change them with `patches:`; `namePrefix`, `commonLabels`/`labels`, `images:` transform all objects.
- `helm list -A`, `helm get values <release> -n <ns>`, `helm upgrade <release> <chart> -n <ns> --set k=v|-f values.yaml`,
  `helm rollback <release> <rev>`.

## Debugging approach
tags: debug events describe logs troubleshoot verify inspect status conditions
- Start broad: `kubectl get <kind> -n <ns> -o wide`, then `kubectl describe` (conditions and events at the bottom),
  then logs. `kubectl get events -n <ns> --sort-by=.lastTimestamp` shows recent changes.
- After a change, confirm the effect on the object the task is about (status, endpoints, rollout status, a request
  from a test pod), not only that the command returned 0.
