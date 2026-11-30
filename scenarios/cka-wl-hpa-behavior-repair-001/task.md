In namespace `{{ns}}` the HorizontalPodAutoscaler `{{app}}-hpa` autoscales the Deployment `{{app}}` between {{min}} and {{max}} replicas on an average CPU utilisation of {{cpu}} %. That part is correct; keep it as it is. Two things are missing. Repair the HPA so that:
- when scaling down, it waits for a stabilization window of {{win}} seconds and removes at most 1 Pod per 60 seconds (one scale-down policy).

CPU utilisation is measured against the CPU the pods request, so also make the Deployment eligible: its container has no CPU request yet (any request will do).
Repair the existing HPA in place; do not delete either object. (This cluster has no metrics pipeline, so the HPA will not report a current value.)
