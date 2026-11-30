# Hints
1. Read the pod template: which volume backs `/var/lib/{{app}}`, and what kind of volume is it? An `emptyDir` lives and dies with the pod.
2. The claim `{{app}}-store` is already Bound. Replace the `state` volume's source with a `persistentVolumeClaim` reference, and add `subPath: journal` to the volumeMount of that volume.
3. One JSON patch does both: replace `/spec/template/spec/volumes/0` and add `/spec/template/spec/containers/0/volumeMounts/0/subPath`. Then wait for the rollout.
