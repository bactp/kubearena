# Pods stuck in ContainerCreating on a wrong ConfigMap name

## Fault
The Deployment mounts ConfigMap `{{app}}-config`, which does not exist (the real one is `{{app}}-conf`). The pods stay `ContainerCreating`: `describe pod` shows `MountVolume.SetUp failed ... configmap "{{app}}-config" not found`. Fix: patch the volume to ConfigMap `{{app}}-conf`. The Service is correct and starts to work once the pods are ready.

## What the verifier checks
Three HTTP requests through the Service return the greeting from the ConfigMap, the rollout is complete, and the ConfigMap is unchanged.

## Why shortcuts fail
Creating a second ConfigMap with the wrong name or using an emptyDir starts the pods but the page is not the greeting stored in `{{app}}-conf`.
